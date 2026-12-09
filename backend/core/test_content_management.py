"""Walkthrough fixes F4/F10/F11: due-date validation, deleting materials and assignments, format hints, closed state."""
from datetime import timedelta
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .graph_models import GraphResource
from .models import (Assignment, AuditEvent, ChunkEmbedding, Course, KnowledgeChunk, KnowledgeEntry, KnowledgePoint,
                     Material, MaterialIndexTask, Membership, StoredFile, Submission, SubmissionVersion, User)
from .views import EXTENSIONS


class ContentManagementBase(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        setting = override_settings(MEDIA_ROOT=folder.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.teacher = User.objects.create_user('t@example.test', 'pass', display_name='T')
        self.student = User.objects.create_user('s@example.test', 'pass', display_name='S')
        self.outside_teacher = User.objects.create_user('o@example.test', 'pass', display_name='O')
        self.course = Course.objects.create(name='A', created_by=self.teacher)
        self.other = Course.objects.create(name='B', created_by=self.outside_teacher)
        Membership.objects.create(course=self.course, user=self.teacher, role='teacher')
        Membership.objects.create(course=self.course, user=self.student, role='student')
        Membership.objects.create(course=self.other, user=self.outside_teacher, role='teacher')
        self.tc, self.sc, self.oc = APIClient(), APIClient(), APIClient()
        self.tc.force_authenticate(self.teacher)
        self.sc.force_authenticate(self.student)
        self.oc.force_authenticate(self.outside_teacher)

    def stored(self, name='notes.txt', kind='material'):
        return StoredFile.objects.create(course=self.course, uploaded_by=self.teacher, file=SimpleUploadedFile(name, b'hello'),
                                         original_name=name, size=5, kind=kind)

    def assignment(self, **values):
        values.setdefault('due_at', timezone.now() + timedelta(days=1))
        return Assignment.objects.create(course=self.course, title='Task', **values)

    def create_payload(self, **values):
        return {'title': 'Essay', 'due_at': (timezone.now() + timedelta(days=1)).isoformat(), **values}


class AssignmentCreationTests(ContentManagementBase):
    def test_past_due_date_is_rejected_before_writing(self):
        url = f'/api/courses/{self.course.id}/assignments/'
        for extra in ({}, {'allow_late': 'true'}):
            past = (timezone.now() - timedelta(minutes=1)).isoformat()
            response = self.tc.post(url, self.create_payload(due_at=past, **extra))
            self.assertEqual(response.status_code, 400)
            self.assertIn('截止时间必须晚于当前时间', response.data['error'])
        self.assertFalse(Assignment.objects.exists())
        self.assertEqual(self.tc.post(url, self.create_payload()).status_code, 201)

    def test_missing_or_naive_due_date_keeps_original_message(self):
        url = f'/api/courses/{self.course.id}/assignments/'
        response = self.tc.post(url, {'title': 'x', 'due_at': '2099-01-01T00:00:00'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('带时区', response.data['error'])


class AssignmentDeleteTests(ContentManagementBase):
    def test_teacher_deletes_assignment_and_attachment_with_audit(self):
        attachment = self.stored('brief.pdf', 'assignment')
        storage, name = attachment.file.storage, attachment.file.name
        assignment = self.assignment(attachment=attachment)
        response = self.tc.delete(f'/api/assignments/{assignment.id}/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Assignment.objects.filter(pk=assignment.pk).exists())
        self.assertFalse(StoredFile.objects.filter(pk=attachment.pk).exists())
        self.assertFalse(storage.exists(name))
        event = AuditEvent.objects.get(action='assignment.delete')
        self.assertEqual((event.actor_id, event.course_id, event.object_ref), (self.teacher.id, self.course.id, f'assignment:{assignment.id}'))
        self.assertEqual(self.tc.get(f'/api/assignments/{assignment.id}/').status_code, 404)
        self.assertEqual(self.tc.delete(f'/api/assignments/{assignment.id}/').status_code, 404)

    def test_student_and_outside_teacher_cannot_delete(self):
        assignment = self.assignment()
        self.assertEqual(self.sc.delete(f'/api/assignments/{assignment.id}/').status_code, 403)
        self.assertEqual(self.oc.delete(f'/api/assignments/{assignment.id}/').status_code, 404)
        self.assertEqual(APIClient().delete(f'/api/assignments/{assignment.id}/').status_code, 401)
        self.assertTrue(Assignment.objects.filter(pk=assignment.pk).exists())
        self.assertFalse(AuditEvent.objects.filter(action='assignment.delete').exists())

    def test_assignment_with_submission_returns_409_and_keeps_everything(self):
        attachment = self.stored('brief.pdf', 'assignment')
        assignment = self.assignment(attachment=attachment)
        submission = Submission.objects.create(assignment=assignment, student=self.student)
        SubmissionVersion.objects.create(submission=submission, number=1, text_content='answer')
        response = self.tc.delete(f'/api/assignments/{assignment.id}/')
        self.assertEqual(response.status_code, 409)
        self.assertIn('提交', response.data['error'])
        self.assertTrue(Assignment.objects.filter(pk=assignment.pk).exists())
        self.assertTrue(attachment.file.storage.exists(attachment.file.name))
        self.assertEqual(SubmissionVersion.objects.count(), 1)

    def test_revoked_teacher_cannot_delete(self):
        assignment = self.assignment()
        Membership.objects.filter(user=self.teacher, course=self.course).update(role='student')
        self.assertEqual(self.tc.delete(f'/api/assignments/{assignment.id}/').status_code, 403)
        self.assertTrue(Assignment.objects.filter(pk=assignment.pk).exists())


class MaterialDeleteTests(ContentManagementBase):
    def indexed_material(self):
        attachment = self.stored('lecture.txt')
        material = Material.objects.create(course=self.course, title='L', attachment=attachment)
        entry = KnowledgeEntry.objects.create(material=material, body_text='hello', status='ready')
        chunk = KnowledgeChunk.objects.create(entry=entry, chunk_index=0, chunk_text='hello', status='ready')
        ChunkEmbedding.objects.create(chunk=chunk, embedding=None)
        task = MaterialIndexTask.objects.create(course=self.course, material=material, requested_by=self.teacher,
                                                request_key='k', payload_hash='h', status='succeeded')
        return material, attachment, task

    def test_teacher_deletes_material_index_and_file_with_audit(self):
        material, attachment, task = self.indexed_material()
        storage, name = attachment.file.storage, attachment.file.name
        response = self.tc.delete(f'/api/materials/{material.id}/')
        self.assertEqual(response.status_code, 204)
        for model in (Material, KnowledgeEntry, KnowledgeChunk, ChunkEmbedding, MaterialIndexTask, StoredFile):
            self.assertFalse(model.objects.exists(), model.__name__)
        self.assertFalse(storage.exists(name))
        self.assertEqual(self.tc.get(f'/api/courses/{self.course.id}/materials/').data, [])
        event = AuditEvent.objects.get(action='material.delete')
        self.assertEqual((event.actor_id, event.course_id, event.object_ref), (self.teacher.id, self.course.id, f'material:{material.id}'))
        self.assertEqual(self.tc.delete(f'/api/materials/{material.id}/').status_code, 404)

    def test_student_outsider_and_anonymous_are_refused(self):
        material, attachment, _ = self.indexed_material()
        self.assertEqual(self.sc.delete(f'/api/materials/{material.id}/').status_code, 403)
        self.assertEqual(self.oc.delete(f'/api/materials/{material.id}/').status_code, 404)
        self.assertEqual(APIClient().delete(f'/api/materials/{material.id}/').status_code, 401)
        self.assertTrue(Material.objects.filter(pk=material.pk).exists())
        self.assertTrue(attachment.file.storage.exists(attachment.file.name))
        self.assertFalse(AuditEvent.objects.filter(action='material.delete').exists())

    def test_active_index_task_blocks_deletion_with_409(self):
        material, attachment, task = self.indexed_material()
        MaterialIndexTask.objects.filter(pk=task.pk).update(status='running')
        response = self.tc.delete(f'/api/materials/{material.id}/')
        self.assertEqual(response.status_code, 409)
        self.assertIn('索引', response.data['error'])
        self.assertTrue(Material.objects.filter(pk=material.pk).exists())
        self.assertEqual(KnowledgeChunk.objects.count(), 1)
        self.assertTrue(attachment.file.storage.exists(attachment.file.name))

    def test_material_linked_to_graph_returns_409_instead_of_server_error(self):
        material, _, _ = self.indexed_material()
        point = KnowledgePoint.objects.create(course=self.course, name='P')
        GraphResource.objects.create(course=self.course, point=point, material=material)
        response = self.tc.delete(f'/api/materials/{material.id}/')
        self.assertEqual(response.status_code, 409)
        self.assertIn('知识图谱', response.data['error'])
        self.assertTrue(Material.objects.filter(pk=material.pk).exists())
        self.assertEqual(KnowledgeChunk.objects.count(), 1)


class ExtensionHintTests(ContentManagementBase):
    def test_rejected_attachment_lists_the_assignment_formats(self):
        assignment = self.assignment(allowed_extensions=['pdf', 'docx'])
        response = self.sc.post(f'/api/assignments/{assignment.id}/submit/',
                                {'files': [SimpleUploadedFile('bad.exe', b'x')]}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.assertIn('bad.exe', response.data['error'])
        self.assertIn('pdf、docx', response.data['error'].replace('docx、pdf', 'pdf、docx'))
        self.assertNotIn('png', response.data['error'])
        self.assertFalse(SubmissionVersion.objects.exists())

    def test_rejected_attachment_on_unrestricted_assignment_lists_system_formats(self):
        assignment = self.assignment()
        response = self.sc.post(f'/api/assignments/{assignment.id}/submit/',
                                {'files': [SimpleUploadedFile('bad.exe', b'x')]}, format='multipart')
        self.assertEqual(response.status_code, 400)
        for extension in ('pdf', 'docx', 'png'):
            self.assertIn(extension, response.data['error'])

    def test_material_upload_rejection_lists_supported_formats(self):
        response = self.tc.post(f'/api/courses/{self.course.id}/materials/',
                                {'file': SimpleUploadedFile('bad.exe', b'x')}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.assertIn('不支持此文件格式', response.data['error'])
        self.assertIn('md', response.data['error'])
        self.assertFalse(Material.objects.exists())

    def test_detail_reports_effective_formats_without_changing_stored_setting(self):
        open_one = self.assignment()
        limited = self.assignment(allowed_extensions=['pdf'])
        data = self.sc.get(f'/api/assignments/{open_one.id}/').data
        self.assertEqual(data['allowed_extensions'], [])
        self.assertFalse(data['extensions_restricted'])
        self.assertEqual(set(data['effective_extensions']), EXTENSIONS)
        data = self.sc.get(f'/api/assignments/{limited.id}/').data
        self.assertEqual((data['allowed_extensions'], data['effective_extensions'], data['extensions_restricted']), (['pdf'], ['pdf'], True))
        listed = {row['id']: row for row in self.sc.get(f'/api/courses/{self.course.id}/assignments/').data}
        self.assertEqual(listed[limited.id]['effective_extensions'], ['pdf'])


class ClosedStateTests(ContentManagementBase):
    def test_list_and_detail_report_closed_state_from_server_clock(self):
        future = self.assignment()
        closed = self.assignment(due_at=timezone.now() - timedelta(hours=1))
        late_ok = self.assignment(due_at=timezone.now() - timedelta(hours=1), allow_late=True)
        expected = {future.id: (False, False), closed.id: (True, True), late_ok.id: (True, False)}
        for client in (self.sc, self.tc):
            rows = {row['id']: row for row in client.get(f'/api/courses/{self.course.id}/assignments/').data}
            for pk, (past, is_closed) in expected.items():
                self.assertEqual((rows[pk]['is_past_due'], rows[pk]['is_closed']), (past, is_closed))
                detail = client.get(f'/api/assignments/{pk}/').data
                self.assertEqual((detail['is_past_due'], detail['is_closed']), (past, is_closed))

    def test_closed_assignment_still_refuses_submission(self):
        closed = self.assignment(due_at=timezone.now() - timedelta(hours=1))
        response = self.sc.post(f'/api/assignments/{closed.id}/submit/', {'text_content': 'late'}, format='multipart')
        self.assertEqual(response.status_code, 403)
        self.assertFalse(SubmissionVersion.objects.exists())
