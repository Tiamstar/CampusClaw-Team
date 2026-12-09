"""Gap-filling backend tests tied to OpenSpec tasks marked as missing tests.

Covers: homework-review 1.5 / 2.3, security-math 3.2, teaching-skill-catalog 1.4 / 2.6 / 3.2 / 3.5,
ux-foundation 3.3 / 5.7. Error bodies follow core/errors.py: only an ``error`` key.
"""
import asyncio
import importlib
import os
from datetime import timedelta
from io import StringIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from asgiref.sync import async_to_sync
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from . import coursework_service, mcp_client, test_coursework, test_homework
from .agent_runtime import ToolContext, builtin_tool_registry
from .models import (AgentThread, AuditEvent, Course, CourseAssistantConfig, Membership,
                     Submission, SubmissionGradeRevision, SubmissionVersion, User)
from .skill_runtime import configure_registry, runtime_config


def bearer(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(RefreshToken.for_user(user).access_token))
    return client


class HomeworkReviewMigrationTests(TransactionTestCase):
    """homework-review 1.5: 0008 copies the legacy single ``attachment`` into the ``files`` relation.

    Method: MigrationExecutor rolls the test database back to 0007, legacy rows are written with the
    historical models, then 0008 is applied and the relation is inspected. Every later migration is
    reversible (0028/0029 use RunPython.noop reverse), so the rollback is feasible; tearDown always
    migrates back to the leaf so later tests see the full schema.
    """
    before = [('core', '0007_baseline_audit')]
    after = [('core', '0008_homework_review')]

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.migrate(targets)
        executor.loader.build_graph()
        return executor.loader.project_state(targets).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def legacy_rows(self, apps):
        User_, Course_ = apps.get_model('core', 'User'), apps.get_model('core', 'Course')
        File, Assignment = apps.get_model('core', 'StoredFile'), apps.get_model('core', 'Assignment')
        Sub, Version = apps.get_model('core', 'Submission'), apps.get_model('core', 'SubmissionVersion')
        teacher = User_.objects.create(email='legacy-teacher@example.test', password='x')
        student = User_.objects.create(email='legacy-student@example.test', password='x')
        course = Course_.objects.create(name='Legacy', created_by=teacher)
        assignment = Assignment.objects.create(course=course, title='Old', due_at=timezone.now())
        submission = Sub.objects.create(assignment=assignment, student=student)
        upload = File.objects.create(course=course, file='legacy/answer.txt', original_name='answer.txt',
                                     size=3, kind='submission', uploaded_by=student)
        return Version, submission, upload

    def test_legacy_attachment_is_copied_and_versions_without_one_stay_empty(self):
        old = self.migrate(self.before)
        Version, submission, upload = self.legacy_rows(old)
        with_file = Version.objects.create(submission=submission, number=1, attachment=upload)
        self.assertFalse(hasattr(Version, 'files'), 'files relation must not exist before 0008')
        new = self.migrate(self.after)
        Version = new.get_model('core', 'SubmissionVersion')
        migrated = Version.objects.get(pk=with_file.pk)
        self.assertEqual(list(migrated.files.values_list('pk', flat=True)), [upload.pk])
        self.assertEqual(migrated.attachment_id, upload.pk)
        self.assertEqual((migrated.text_content, migrated.submission_key, migrated.grading_revision, migrated.score),
                         ('', '', 0, None))

    def test_version_without_legacy_attachment_gets_no_file_and_rerun_is_idempotent(self):
        old = self.migrate(self.before)
        Version, submission, upload = self.legacy_rows(old)
        Version.objects.create(submission=submission, number=1, attachment=upload)
        # attachment was NOT NULL in 0001; 0008 makes it nullable, so the empty case exists only afterwards.
        new = self.migrate(self.after)
        Version = new.get_model('core', 'SubmissionVersion')
        empty = Version.objects.create(submission=Version.objects.get(number=1).submission, number=2, text_content='text only')
        module = importlib.import_module('core.migrations.0008_homework_review')
        module.copy_legacy_attachments(new, None)
        module.copy_legacy_attachments(new, None)
        relation = Version.files.through
        self.assertEqual(relation.objects.count(), 1)
        self.assertEqual(empty.files.count(), 0)
        self.assertEqual(relation.objects.get().storedfile_id, upload.pk)


class GradeWriteDeniedTests(TestCase):
    """homework-review 2.3: a student cannot grade or publish; both attempts are audited."""
    setUp = test_homework.HomeworkTests.setUp
    submit = test_homework.HomeworkTests.submit
    upload = test_homework.HomeworkTests.upload
    grade = test_homework.HomeworkTests.grade
    publication = test_homework.HomeworkTests.publication

    def assert_denied(self, client, response, version_id):
        self.assertEqual(response.status_code, 403)
        self.assertEqual(set(response.json()), {'error'})
        event = AuditEvent.objects.get(action='grade.write.denied', request_id=response['X-Request-ID'])
        self.assertEqual((event.actor_id, event.course_id, event.status, event.object_ref),
                         (self.student.pk, self.course.pk, '403', f'version:{version_id}'))
        self.assertNotIn('private feedback', str(event.__dict__))

    def test_student_grade_and_publication_return_403_with_audit_and_no_write(self):
        version_id = self.submit(text_content='my answer').data['id']
        url = f'/api/submission-versions/{version_id}/'
        grade = self.sc.post(url + 'grade/', {'score': '85.50', 'feedback': 'private feedback',
                                              'expected_revision': 0, 'published': True}, format='json')
        self.assert_denied(self.sc, grade, version_id)
        publication = self.sc.post(url + 'publication/', {'published': True, 'expected_revision': 0}, format='json')
        self.assert_denied(self.sc, publication, version_id)
        self.assertEqual(AuditEvent.objects.filter(action='grade.write.denied').count(), 2)
        version = SubmissionVersion.objects.get(pk=version_id)
        self.assertEqual((version.score, version.published_at, version.grading_revision, version.feedback),
                         (None, None, 0, ''))
        self.assertFalse(SubmissionGradeRevision.objects.exists())

    def test_teacher_of_same_course_still_succeeds_after_denial(self):
        version_id = self.submit(text_content='my answer').data['id']
        self.assertEqual(self.sc.post(f'/api/submission-versions/{version_id}/grade/',
                                      {'score': '90', 'expected_revision': 0}, format='json').status_code, 403)
        self.assertEqual(self.grade(version_id).status_code, 200)
        self.assertEqual(AuditEvent.objects.filter(action='grade.write.denied').count(), 1)


class MCPTimeoutSelectionTests(TestCase):
    """security-math 3.2: tools/call gets 55 s, every other RPC 15 s. Nothing really waits."""
    server = SimpleNamespace(url='http://localhost/mcp', token_env='', session_id='')

    def run_rpc(self, method, **patches):
        seen = {'wait': [], 'client': []}
        real_timeout, real_client = mcp_client.asyncio.timeout, httpx.AsyncClient

        def handle(request):
            return httpx.Response(200, json={'jsonrpc': '2.0', 'id': 1, 'result': {'ok': True}})

        def client(**kwargs):
            seen['client'].append(kwargs['timeout'])
            return real_client(transport=httpx.MockTransport(handle), **kwargs)

        def wait(delay):
            seen['wait'].append(delay)
            return real_timeout(delay)

        with patch.dict('os.environ', {'MCP_ALLOWED_HOSTS': 'localhost'}), \
                patch.object(mcp_client.asyncio, 'timeout', side_effect=wait), \
                patch('core.mcp_client.httpx.AsyncClient', side_effect=client):
            result, _ = async_to_sync(mcp_client.rpc)(self.server, method, {})
        self.assertEqual(result, {'ok': True})
        return seen

    def test_constants(self):
        self.assertEqual((mcp_client.RPC_CALL_TIMEOUT, mcp_client.RPC_TIMEOUT), (55, 15))

    def test_tools_call_uses_55_and_other_methods_use_15(self):
        self.assertEqual(self.run_rpc('tools/call'), {'wait': [55], 'client': [55]})
        for method in ['tools/list', 'initialize', 'resources/read']:
            self.assertEqual(self.run_rpc(method), {'wait': [15], 'client': [15]}, method)

    def test_limits_are_independent_and_exceeding_tools_call_limit_fails(self):
        # Shrinking the generic limit must not shorten tools/call, and the other way round.
        with patch('core.mcp_client.RPC_TIMEOUT', 1):
            self.assertEqual(self.run_rpc('tools/call')['wait'], [55])
        with patch('core.mcp_client.RPC_CALL_TIMEOUT', 1):
            self.assertEqual(self.run_rpc('tools/list')['wait'], [15])

        class Slow(httpx.AsyncByteStream):
            async def __aiter__(self):
                await asyncio.sleep(.2)
                yield b'{}'

        real_client = httpx.AsyncClient

        def client(**kwargs):
            return real_client(transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=Slow())), **kwargs)

        with patch.dict('os.environ', {'MCP_ALLOWED_HOSTS': 'localhost'}), \
                patch('core.mcp_client.httpx.AsyncClient', side_effect=client), \
                patch('core.mcp_client.RPC_CALL_TIMEOUT', .05):
            with self.assertRaisesRegex(ValueError, '总时限'):
                async_to_sync(mcp_client.rpc)(self.server, 'tools/call', {})


class TeachingCatalogAuthTests(TestCase):
    """teaching-skill-catalog 1.4: the catalog needs a login."""

    def test_anonymous_and_bad_token_get_401_with_only_error_key(self):
        anonymous = APIClient().get('/api/agent/catalog/')
        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(anonymous.json(), {'error': '请先登录'})
        forged = APIClient()
        forged.credentials(HTTP_AUTHORIZATION='Bearer not-a-token')
        response = forged.get('/api/agent/catalog/')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(set(response.json()), {'error'})

    def test_logged_in_user_gets_catalog_and_post_is_405(self):
        user = User.objects.create_user('catalog@example.test', 'pass')
        response = bearer(user).get('/api/agent/catalog/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('learning-analytics', [skill['id'] for skill in response.json()['skills']])
        self.assertEqual(bearer(user).post('/api/agent/catalog/').status_code, 405)


class AssistantConfigKnowledgeTests(TestCase):
    """teaching-skill-catalog 2.6: omitting use_knowledge keeps the stored value (backend)."""

    def setUp(self):
        self.teacher = User.objects.create_user('kb-teacher@example.test', 'pass')
        self.course = Course.objects.create(name='KB', created_by=self.teacher)
        Membership.objects.create(course=self.course, user=self.teacher, role='teacher')
        self.client = bearer(self.teacher)
        self.url = f'/api/courses/{self.course.pk}/assistant/'

    def put(self, **data):
        return self.client.put(self.url, data, format='json')

    def test_missing_use_knowledge_keeps_true_and_false(self):
        config = CourseAssistantConfig.objects.create(course=self.course, edited_by=self.teacher, use_knowledge=True)
        response = self.put(revision=0, template='changed {{course}}')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIs(response.json()['use_knowledge'], True)
        config.refresh_from_db()
        self.assertEqual((config.use_knowledge, config.revision, config.template), (True, 1, 'changed {{course}}'))
        self.assertEqual(self.put(revision=1, use_knowledge=False).status_code, 200)
        response = self.put(revision=2, app_id='lesson')
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()['use_knowledge'], False)
        config.refresh_from_db()
        self.assertIs(config.use_knowledge, False)

    def test_non_boolean_use_knowledge_is_rejected_and_value_kept(self):
        config = CourseAssistantConfig.objects.create(course=self.course, edited_by=self.teacher, use_knowledge=True)
        for bad in ['false', 0, None]:
            response = self.put(revision=0, use_knowledge=bad)
            self.assertEqual(response.status_code, 400, bad)
            self.assertEqual(response.json(), {'error': '知识库设置必须是布尔值'})
        config.refresh_from_db()
        self.assertEqual((config.use_knowledge, config.revision), (True, 0))


class BoundScriptSkillTests(TransactionTestCase):
    """teaching-skill-catalog 3.2: run_skill_script is declared for script skills and confined to scripts/."""

    def setUp(self):
        self.teacher = User.objects.create_user('script-teacher@example.test', 'pass')
        self.course = Course.objects.create(name='Scripts', created_by=self.teacher)
        Membership.objects.create(course=self.course, user=self.teacher, role='teacher')
        self.thread = AgentThread.objects.create(owner=self.teacher, course=self.course)

    def registry(self, skill_ids):
        CourseAssistantConfig.objects.create(course=self.course, edited_by=self.teacher, skill_ids=skill_ids)
        _, _, selected, servers, _ = runtime_config(self.teacher, self.course.pk)
        registry = builtin_tool_registry()
        configure_registry(registry, selected, servers)
        return registry, {spec.name for spec in registry.describe()}

    def call(self, registry, arguments):
        context = ToolContext(self.teacher, self.thread, frozenset({'skill.read'}), 'req-script', 0)
        return async_to_sync(registry.execute)('run_skill_script', arguments, context)

    def test_script_skill_declares_tool_and_prompt_only_skill_does_not(self):
        _, names = self.registry(['learning-analytics'])
        self.assertIn('run_skill_script', names)
        CourseAssistantConfig.objects.all().delete()
        _, names = self.registry(['lesson-plan-builder'])
        self.assertIn('read_skill', names)
        self.assertNotIn('run_skill_script', names)

    def test_non_scripts_path_unlisted_script_and_unbound_skill_are_errors_without_sandbox_call(self):
        registry, _ = self.registry(['learning-analytics'])
        skill = next(s for s in runtime_config(self.teacher, self.course.pk)[2] if s['id'] == 'learning-analytics')
        reference = next(path for path in skill['resources'] if not path.startswith('scripts/'))
        sandbox = MagicMock()
        with patch('httpx.AsyncClient', sandbox):
            for arguments, message in [
                ({'skill_id': 'learning-analytics', 'path': reference}, '脚本不存在或未绑定技能'),
                ({'skill_id': 'learning-analytics', 'path': 'scripts/not_listed.py'}, '脚本不存在或未绑定技能'),
                ({'skill_id': 'learning-analytics', 'path': '../scripts/summarize_numbers.py'}, '脚本不存在或未绑定技能'),
                # Not bound to this course: the tool schema's enum already rejects it.
                ({'skill_id': 'lesson-plan-builder', 'path': 'scripts/summarize_numbers.py'}, '工具参数无效'),
            ]:
                with self.assertRaises(ValueError) as caught:
                    self.call(registry, arguments)
                self.assertIn(message, str(caught.exception))
        sandbox.assert_not_called()

    def test_listed_script_reaches_sandbox_with_entrypoint(self):
        registry, _ = self.registry(['learning-analytics'])
        response = MagicMock(status_code=200)
        response.json.return_value = {'exit_code': 0, 'stdout': '21.0', 'stderr': '', 'files': []}
        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=False)
        client.post = AsyncMock(return_value=response)
        with patch('httpx.AsyncClient', return_value=client):
            result = self.call(registry, {'skill_id': 'learning-analytics', 'path': 'scripts/summarize_numbers.py', 'args': ['12']})
        self.assertEqual(client.post.call_args.kwargs['json']['entrypoint'], 'scripts/summarize_numbers.py')
        self.assertEqual(client.post.call_args.kwargs['json']['args'], ['12'])
        self.assertIs(result['isError'], False)


class VerifyTeachingSkillsGuardTests(TestCase):
    """teaching-skill-catalog 3.5: the live check refuses to run without --real or with the mock provider."""

    def run_command(self, *args, provider):
        with patch.dict('os.environ'):
            os.environ.pop('MODEL_PROVIDER', None)
            if provider:
                os.environ['MODEL_PROVIDER'] = provider
            return call_command('verify_teaching_skills', *args, stdout=StringIO())

    def test_refuses_without_real_or_with_mock_provider_and_creates_nothing(self):
        users, courses = User.objects.count(), Course.objects.count()
        for args, provider in [((), 'openai'), ((), 'mock'), (('--real',), 'mock'), (('--real',), None)]:
            with self.assertRaisesRegex(CommandError, '--real with a configured real provider'):
                self.run_command(*args, provider=provider)
        self.assertEqual((User.objects.count(), Course.objects.count()), (users, courses))


class GradingQueueOrderAndPagingTests(TestCase):
    """ux-foundation 3.3: queue sorted by submitted_at, 30 per page, next_page points to the following page."""
    setUp = test_homework.HomeworkTests.setUp

    def fill(self, count):
        base = timezone.now() - timedelta(days=1)
        versions = []
        for i in range(count):
            student = User.objects.create_user(f'queue{i}@example.test', 'pass', display_name=f'Q{i}')
            Membership.objects.create(course=self.course, user=student, role='student')
            submission = Submission.objects.create(assignment=self.a, student=student)
            # Later-created rows are EARLIER submissions, so pk order is the reverse of time order.
            versions.append(SubmissionVersion.objects.create(
                submission=submission, number=1, text_content=str(i), submitted_at=base + timedelta(minutes=count - i)))
        return sorted(versions, key=lambda v: v.submitted_at)

    def test_31_items_split_30_and_1_in_submission_time_order(self):
        expected = [v.pk for v in self.fill(31)]
        first = self.tc.get('/api/grading-queue/').json()
        self.assertEqual([i['version_id'] for i in first['items']], expected[:30])
        self.assertEqual(first['next_page'], 2)
        times = [i['submitted_at'] for i in first['items']]
        self.assertEqual(times, sorted(times))
        second = self.tc.get('/api/grading-queue/?page=2').json()
        self.assertEqual([i['version_id'] for i in second['items']], expected[30:])
        self.assertIsNone(second['next_page'])
        third = self.tc.get('/api/grading-queue/?page=3').json()
        self.assertEqual(third, {'items': [], 'next_page': None})

    def test_exactly_30_items_has_no_next_page_and_bad_page_is_400(self):
        self.fill(30)
        body = self.tc.get('/api/grading-queue/').json()
        self.assertEqual((len(body['items']), body['next_page']), (30, None))
        for page in ['0', '10001', 'x', '-1']:
            response = self.tc.get(f'/api/grading-queue/?page={page}')
            self.assertEqual(response.status_code, 400, page)
            self.assertEqual(response.json(), {'error': '页码无效'})
        self.assertEqual(self.sc.get('/api/grading-queue/').json()['items'], [])


class WrongAnswerNoteTests(TestCase):
    """ux-foundation 5.7: notes over 500 characters are 400; saving a note never calls a model."""
    setUp = test_homework.HomeworkTests.setUp
    submit = test_homework.HomeworkTests.submit
    upload = test_homework.HomeworkTests.upload
    grade = test_homework.HomeworkTests.grade
    publication = test_homework.HomeworkTests.publication
    seed = test_coursework.CourseworkTests.seed
    enqueue = test_coursework.CourseworkTests.enqueue
    response = test_coursework.CourseworkTests.response
    process = test_coursework.CourseworkTests.process
    reviewed_grade = test_coursework.CourseworkTests.reviewed_grade

    def prepare(self):
        self.seed()
        pk = self.enqueue().data['id']
        self.process(pk)
        self.assertEqual(self.reviewed_grade(pk).status_code, 200)
        return f'/api/submission-versions/{self.vid}/wrong-answer-reviews/'

    def save(self, url, note, expected=0):
        return self.sc.post(url, {'item_id': 'c1', 'status': 'reviewing', 'grade_revision': 1,
                                  'expected_revision': expected, 'note': note}, format='json')

    def test_501_characters_rejected_500_accepted_and_no_model_called(self):
        from .coursework_models import WrongAnswerReview
        url = self.prepare()
        with patch.object(coursework_service, 'model_stream') as stream, \
                patch.object(coursework_service, 'generate') as generate, \
                patch('core.agent_runtime.model_stream') as runtime_stream:
            too_long = self.save(url, '备' * 501)
            self.assertEqual(too_long.status_code, 400)
            self.assertEqual(too_long.json(), {'error': '复习备注最多500字'})
            self.assertFalse(WrongAnswerReview.objects.exists())
            self.assertEqual(self.save(url, ['not text']).status_code, 400)
            saved = self.save(url, '备' * 500)
            self.assertEqual(saved.status_code, 200, saved.content)
            self.assertEqual(len(saved.json()['note']), 500)
            self.assertEqual(self.save(url, '备' * 501, expected=1).status_code, 400)
            stream.assert_not_called()
            generate.assert_not_called()
            runtime_stream.assert_not_called()
        self.assertEqual(WrongAnswerReview.objects.get().note, '备' * 500)
        self.assertEqual(WrongAnswerReview.objects.get().revision, 1)
