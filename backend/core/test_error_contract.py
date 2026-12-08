"""Error contract: non-members see 404 with the same fixed body as a missing object; members without the role get 403.

Found by the 2026-12-08 simulated-user walkthrough (F5, F6, F7): other-class objects answered 403 or a different 404
text than missing ones, DRF defaults leaked English text and model names, and some bodies used `detail` instead of `error`.
Permissions come from real Membership rows, never from request data.
"""
from datetime import timedelta
from unittest.mock import patch

from django.test import Client, TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .errors import NOT_FOUND_MESSAGE
from .models import (Assignment, Course, CourseworkTask, ForumPost, KnowledgePoint, Material, MaterialIndexTask, Membership,
                     Quiz, QuizAttempt, StoredFile, SubmissionVersion, User)

MISSING = 999999
NOT_FOUND_BODY = {'error': NOT_FOUND_MESSAGE}


def client_for(user):
    client = APIClient()  # a real bearer token: the agent/platform views are plain Django views
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    return client


class ErrorContractBase(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user('ec-teacher@example.test', 'pw', display_name='T')
        self.student = User.objects.create_user('ec-student@example.test', 'pw', display_name='S')
        self.rival_teacher = User.objects.create_user('ec-rival@example.test', 'pw', display_name='R')
        self.stranger = User.objects.create_user('ec-stranger@example.test', 'pw', display_name='X')
        self.course = Course.objects.create(name='A', created_by=self.teacher)
        self.other = Course.objects.create(name='B', created_by=self.rival_teacher)
        for course, user, role in [(self.course, self.teacher, 'teacher'), (self.course, self.student, 'student'),
                                   (self.other, self.rival_teacher, 'teacher')]:
            Membership.objects.create(course=course, user=user, role=role)
        now = timezone.now()
        self.assignment = Assignment.objects.create(course=self.course, title='Task', due_at=now + timedelta(days=1))
        self.assignment_file = StoredFile.objects.create(course=self.course, uploaded_by=self.teacher, file='ec-a.txt',
                                                         original_name='a.txt', size=1, kind='assignment')
        self.assignment.attachment = self.assignment_file
        self.assignment.save()
        self.version_id = client_for(self.student).post(
            f'/api/assignments/{self.assignment.id}/submit/', {'text_content': 'my answer'}, format='json').data['id']
        self.version = SubmissionVersion.objects.get(pk=self.version_id)
        self.submission_file = StoredFile.objects.create(course=self.course, uploaded_by=self.student, file='ec-s.txt',
                                                         original_name='s.txt', size=1, kind='submission')
        self.version.files.set([self.submission_file])
        self.material_file = StoredFile.objects.create(course=self.course, uploaded_by=self.teacher, file='ec-m.txt',
                                                       original_name='m.txt', size=1, kind='material')
        self.material = Material.objects.create(course=self.course, title='M', attachment=self.material_file)
        self.index_task = MaterialIndexTask.objects.create(course=self.course, material=self.material, requested_by=self.teacher,
                                                           request_key='ec', payload_hash='0' * 64, status='failed')
        self.quiz = Quiz.objects.create(course=self.course, title='Q', opens_at=now - timedelta(days=1),
                                        closes_at=now + timedelta(days=1), answers_at=now + timedelta(days=1))
        self.attempt = QuizAttempt.objects.create(quiz=self.quiz, student=self.student, number=1, status='submitted',
                                                  deadline=now, snapshot_hash='x', snapshot=[], scores={}, answers={})
        self.post = ForumPost.objects.create(course=self.course, author=self.student, title='P', body='b')
        self.point = KnowledgePoint.objects.create(course=self.course, name='K')
        self.ai_task = CourseworkTask.objects.create(course=self.course, version=self.version, creator=self.teacher, kind='grading',
                                                     skill_id='s', settings_revision=0, request_key='ec', basis={}, basis_hash='h')


# (method, url template, placeholder -> attribute path of the real object). Each row is probed once with a real
# class-A object and once with a missing id.
OBJECT_ENDPOINTS = [
    ('GET', '/api/assignments/{assignment}/', 'assignment'),
    ('GET', '/api/assignments/{assignment}/submissions/', 'assignment'),
    ('POST', '/api/assignments/{assignment}/submit/', 'assignment'),
    ('GET', '/api/submission-tasks/{task}/', 'version'),
    ('GET', '/api/files/{file}/download/', 'assignment_file'),
    ('GET', '/api/files/{file}/preview/', 'assignment_file'),
    ('GET', '/api/files/{file}/download/', 'submission_file'),
    ('GET', '/api/files/{file}/preview/', 'submission_file'),
    ('GET', '/api/files/{file}/download/', 'material_file'),
    ('GET', '/api/files/{file}/preview/', 'material_file'),
    ('POST', '/api/submission-versions/{version}/review/', 'version'),
    ('POST', '/api/submission-versions/{version}/grade/', 'version'),
    ('POST', '/api/submission-versions/{version}/publication/', 'version'),
    ('GET', '/api/submission-versions/{version}/ai-tasks/', 'version'),
    ('GET', '/api/coursework-tasks/{task}/', 'ai_task'),
    ('GET', '/api/materials/{material}/index-tasks/', 'material'),
    ('POST', '/api/materials/{material}/reindex/', 'material'),
    ('GET', '/api/materials/{material}/preview/', 'material'),
    ('GET', '/api/index-tasks/{task}/', 'index_task'),
    ('POST', '/api/quizzes/{quiz}/publish/', 'quiz'),
    ('GET', '/api/quizzes/{quiz}/attempts/', 'quiz'),
    ('GET', '/api/quizzes/{quiz}/statistics/', 'quiz'),
    ('GET', '/api/quiz-attempts/{attempt}/', 'attempt'),
    ('GET', '/api/quiz-attempts/{attempt}/comparison/', 'attempt'),
    ('GET', '/api/forum/posts/{post}/', 'post'),
    ('GET', '/api/forum/posts/{post}/replies/', 'post'),
    ('GET', '/api/graph/points/{point}/resources/', 'point'),
]
COURSE_ENDPOINTS = [
    ('GET', 'courses/{c}/'), ('GET', 'courses/{c}/icon/'), ('GET', 'courses/{c}/members/'), ('POST', 'courses/{c}/code/reset/'),
    ('GET', 'courses/{c}/materials/'), ('POST', 'courses/{c}/materials/'),
    ('GET', 'courses/{c}/assignments/'), ('POST', 'courses/{c}/assignments/'), ('GET', 'courses/{c}/overview/'),
    ('GET', 'courses/{c}/audit-events/'), ('GET', 'courses/{c}/skill-monitor/'), ('GET', 'courses/{c}/coursework-settings/'),
    ('GET', 'courses/{c}/wrong-answers/'), ('GET', 'courses/{c}/assistant/'), ('GET', 'courses/{c}/learning/'),
    ('GET', 'courses/{c}/gradebook/'), ('GET', 'courses/{c}/grade-policy/'), ('GET', 'courses/{c}/graph/'),
    ('GET', 'courses/{c}/forum/posts/'), ('GET', 'courses/{c}/quizzes/'), ('GET', 'courses/{c}/questions/'),
    ('GET', 'courses/{c}/exam-sources/'), ('GET', 'courses/{c}/diagnostic-reports/'), ('GET', 'courses/{c}/review-plans/'),
    ('GET', 'courses/{c}/knowledge/search/?q=x'),
]


class NonMemberLooksLikeMissingTests(ErrorContractBase):
    def probe(self, client, method, url):
        return client.generic(method, url, '{}', content_type='application/json')

    def object_url(self, template, kind, real):
        return template.format(**{key: (getattr(self, kind).pk if real else MISSING)
                                  for key in ('assignment', 'task', 'file', 'version', 'material', 'quiz', 'attempt', 'post', 'point')})

    def test_object_by_id_is_404_with_missing_body_for_non_members(self):
        for user in (self.rival_teacher, self.stranger):
            client = client_for(user)
            for method, template, kind in OBJECT_ENDPOINTS:
                with self.subTest(user=user.email, method=method, url=template, kind=kind):
                    real = self.probe(client, method, self.object_url(template, kind, True))
                    missing = self.probe(client, method, self.object_url(template, kind, False))
                    self.assertEqual((real.status_code, real.json()), (404, NOT_FOUND_BODY))
                    self.assertEqual((missing.status_code, missing.json()), (404, NOT_FOUND_BODY))

    def test_course_endpoints_are_404_for_existing_and_missing_courses(self):
        for user in (self.rival_teacher, self.stranger):
            client = client_for(user)
            for method, template in COURSE_ENDPOINTS:
                with self.subTest(user=user.email, method=method, url=template):
                    url = '/api/' + template
                    real = self.probe(client, method, url.format(c=self.course.pk))
                    missing = self.probe(client, method, url.format(c=MISSING))
                    self.assertEqual((real.status_code, real.json()), (404, NOT_FOUND_BODY))
                    self.assertEqual((missing.status_code, missing.json()), (404, NOT_FOUND_BODY))

    def test_members_without_the_role_still_get_403_not_404(self):
        client = client_for(self.student)
        for method, url in [('POST', f'/api/courses/{self.course.pk}/code/reset/'),
                            ('POST', f'/api/courses/{self.course.pk}/assignments/'),
                            ('POST', f'/api/courses/{self.course.pk}/materials/'),
                            ('GET', f'/api/courses/{self.course.pk}/audit-events/'),
                            ('GET', f'/api/courses/{self.course.pk}/skill-monitor/'),
                            ('GET', f'/api/assignments/{self.assignment.pk}/submissions/'),
                            ('POST', f'/api/submission-versions/{self.version_id}/grade/'),
                            ('POST', f'/api/submission-versions/{self.version_id}/publication/'),
                            ('POST', f'/api/submission-versions/{self.version_id}/review/'),
                            ('GET', f'/api/index-tasks/{self.index_task.pk}/'),
                            ('GET', f'/api/materials/{self.material.pk}/index-tasks/'),
                            ('POST', f'/api/quizzes/{self.quiz.pk}/publish/'),
                            ('GET', f'/api/quizzes/{self.quiz.pk}/statistics/')]:
            with self.subTest(url=url):
                response = self.probe(client, method, url)
                self.assertEqual(response.status_code, 403)
                self.assertNotEqual(response.json(), NOT_FOUND_BODY)
                self.assertEqual(list(response.json()), ['error'])

    def test_teacher_cannot_submit_and_stays_403_inside_own_course(self):
        response = self.probe(client_for(self.teacher), 'POST', f'/api/assignments/{self.assignment.pk}/submit/')
        self.assertEqual(response.status_code, 403)

    def test_student_cannot_read_a_classmates_submission_task(self):
        classmate = User.objects.create_user('ec-mate@example.test', 'pw')
        Membership.objects.create(course=self.course, user=classmate, role='student')
        response = client_for(classmate).get(f'/api/submission-tasks/{self.version_id}/')
        self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND_BODY))

    def test_denied_grading_by_outsider_is_still_audited(self):
        from .models import AuditEvent
        client_for(self.rival_teacher).post(f'/api/submission-versions/{self.version_id}/grade/', {}, format='json')
        self.assertTrue(AuditEvent.objects.filter(action='grade.write.denied', actor_id=self.rival_teacher.pk).exists())


class FixedChineseErrorBodyTests(ErrorContractBase):
    def test_missing_objects_do_not_leak_model_names_or_english(self):
        client = client_for(self.student)
        for url in [f'/api/files/{MISSING}/download/', f'/api/assignments/{MISSING}/', f'/api/submission-tasks/{MISSING}/',
                    f'/api/submission-versions/{MISSING}/grade/']:
            with self.subTest(url=url):
                response = client.generic('POST' if 'grade' in url else 'GET', url, '{}', content_type='application/json')
                self.assertEqual((response.status_code, response.json()), (404, NOT_FOUND_BODY))
                for word in ('StoredFile', 'Assignment', 'SubmissionVersion', 'No ', 'matches'):
                    self.assertNotIn(word, response.content.decode())

    def test_every_error_body_uses_the_error_key_not_detail(self):
        teacher, student = client_for(self.teacher), client_for(self.student)
        grade_denied = student.post(f'/api/submission-versions/{self.version_id}/grade/', {}, format='json')
        self.assertEqual((grade_denied.status_code, list(grade_denied.json())), (403, ['error']))
        self.assertEqual(grade_denied.json()['error'], '仅任课教师可批改')
        Assignment.objects.filter(pk=self.assignment.pk).update(due_at=timezone.now() - timedelta(days=1), allow_late=False)
        late = student.post(f'/api/assignments/{self.assignment.pk}/submit/', {'text_content': 'again'}, format='json')
        self.assertEqual((late.status_code, late.json()), (403, {'error': '作业已截止'}))
        expired = teacher.post(f'/api/submission-versions/{self.version_id}/grade/',
                               {'score': '1', 'feedback': '', 'published': 'x', 'expected_revision': 0}, format='json')
        self.assertEqual(list(expired.json()), ['error'])

    def test_malformed_json_unauthenticated_and_bad_token_use_fixed_chinese_text(self):
        teacher = client_for(self.teacher)
        broken = teacher.post(f'/api/courses/{self.course.pk}/assignments/', '{broken', content_type='application/json')
        self.assertEqual(broken.status_code, 400)
        self.assertEqual(list(broken.json()), ['error'])
        self.assertNotIn('JSON parse error', broken.content.decode())
        anonymous = APIClient().get('/api/me/')
        self.assertEqual((anonymous.status_code, list(anonymous.json())), (401, ['error']))
        self.assertNotIn('credentials', anonymous.content.decode())
        bad = APIClient()
        bad.credentials(HTTP_AUTHORIZATION='Bearer not-a-token')
        invalid = bad.get('/api/me/')
        self.assertEqual((invalid.status_code, list(invalid.json())), (401, ['error']))
        for word in ('token', 'Token', 'valid', 'messages', 'Given'):
            self.assertNotIn(word, invalid.content.decode())
        wrong_method = teacher.delete(f'/api/courses/{self.course.pk}/members/')
        self.assertEqual((wrong_method.status_code, list(wrong_method.json())), (405, ['error']))
        self.assertNotIn('not allowed', wrong_method.content.decode())

    def test_expired_access_token_is_401_with_fixed_text(self):
        token = RefreshToken.for_user(self.teacher).access_token
        token.set_exp(lifetime=-timedelta(minutes=1))
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = client.get('/api/me/')
        self.assertEqual((response.status_code, list(response.json())), (401, ['error']))
        self.assertNotIn('expired', response.content.decode())


class DjangoLevelJsonErrorTests(ErrorContractBase):
    def test_unmatched_and_non_integer_api_paths_return_json_404(self):
        client = Client()
        for path in ['/api/assignments/abc/', '/api/does-not-exist/', f'/api/courses/{"9" * 40}/x/',
                     '/api/files/1.5/download/']:
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response['Content-Type'], 'application/json')
                self.assertEqual(response.json(), NOT_FOUND_BODY)

    def test_non_api_404_stays_the_django_page(self):
        response = Client().get('/not-an-api-path/')
        self.assertEqual(response.status_code, 404)
        self.assertNotIn('application/json', response['Content-Type'])

    def test_api_500_is_json_without_internals(self):
        client = Client(raise_request_exception=False)
        token = RefreshToken.for_user(self.teacher).access_token
        with patch('core.views.member', side_effect=RuntimeError('secret-internal-path /app/core')):
            response = client.get(f'/api/courses/{self.course.pk}/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertEqual(list(response.json()), ['error'])
        self.assertNotIn('secret', response.content.decode())
