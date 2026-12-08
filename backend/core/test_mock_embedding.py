"""Demo-mode embeddings and search degradation.

A fresh checkout runs with MODEL_PROVIDER=mock and no embedding service. Lecture indexing
used to fail there with dependency_failed (found by the 2026-12-08 simulated-user walkthrough).
"""
import math
import tempfile
from pathlib import Path
from unittest.mock import patch, AsyncMock

from asgiref.sync import async_to_sync
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .agent_runtime import (embed_texts, mock_embedding, search, keyword_search, RuntimeErrorWithStatus,
                            MOCK_EMBEDDING_MODEL)
from .index_service import process
from .models import User, Course, Membership, MaterialIndexTask, KnowledgeChunk

NO_EMBEDDING = {'EMBEDDING_BASE_URL': '', 'EMBEDDING_API_BASE': '', 'EMBEDDING_API_KEY': '',
                'EMBEDDING_MODEL': '', 'MODEL_API_KEY': ''}


class MockEmbeddingTests(SimpleTestCase):
    def test_vectors_are_valid_deterministic_and_normalised(self):
        with patch.dict('os.environ', {**NO_EMBEDDING, 'MODEL_PROVIDER': 'mock'}):
            vectors, model = async_to_sync(embed_texts)(['量子退火实验课', 'abc', ''])
            again, _ = async_to_sync(embed_texts)(['量子退火实验课', 'abc', ''])
        self.assertEqual(model, MOCK_EMBEDDING_MODEL)
        self.assertEqual(vectors, again)
        for vector in vectors:
            self.assertEqual(len(vector), 2048)
            self.assertTrue(all(math.isfinite(v) for v in vector))
            self.assertAlmostEqual(math.sqrt(sum(v * v for v in vector)), 1.0, places=6)

    def test_overlapping_texts_are_closer_than_unrelated_ones(self):
        a, b, c = mock_embedding('量子退火实验课讲义'), mock_embedding('量子退火实验'), mock_embedding('古典园林概论')
        dot = lambda x, y: sum(i * j for i, j in zip(x, y))
        self.assertGreater(dot(a, b), dot(a, c))

    def test_configured_real_provider_without_embedding_service_still_fails(self):
        with patch.dict('os.environ', {**NO_EMBEDDING, 'MODEL_PROVIDER': 'openai'}):
            with self.assertRaises(RuntimeErrorWithStatus):
                async_to_sync(embed_texts)(['x'])


class MockModeIndexingTests(TransactionTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=Path(directory.name))
        override.enable(); self.addCleanup(override.disable)
        env = patch.dict('os.environ', {**NO_EMBEDDING, 'MODEL_PROVIDER': 'mock'})
        env.start(); self.addCleanup(env.stop)
        self.teacher = User.objects.create_user('mock-embed-teacher@test.example', 'test-password')
        self.course = Course.objects.create(name='Mock embedding', created_by=self.teacher)
        Membership.objects.create(user=self.teacher, course=self.course, role='teacher')
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(RefreshToken.for_user(self.teacher).access_token))

    def index_lecture(self, body='量子退火实验课讲义。第一次实验要求提交最大割的求解报告。'):
        response = self.client.post(f'/api/courses/{self.course.pk}/materials/',
            {'request_key': 'mock-embed', 'title': '讲义', 'file': SimpleUploadedFile('a.md', body.encode())}, format='multipart')
        self.assertEqual(response.status_code, 202, response.content)
        task = MaterialIndexTask.objects.get(pk=response.data['index_task']['id'])
        self.assertTrue(process(task.pk))
        task.refresh_from_db()
        return task

    def test_lecture_indexes_without_an_embedding_service(self):
        task = self.index_lecture()
        self.assertEqual((task.status, task.error_code), ('succeeded', ''))
        self.assertTrue(KnowledgeChunk.objects.filter(entry__material_id=task.material_id, status='ready').exists())

    def test_short_chinese_query_hits_the_chunk_with_a_source(self):
        task = self.index_lecture('量子退火实验课讲义。' + '无关内容。' * 80)
        for mode in ('keyword', 'hybrid'):
            with self.subTest(mode=mode):
                response = self.client.get(f'/api/courses/{self.course.pk}/knowledge/search/', {'q': '量子退火', 'mode': mode})
                self.assertEqual(response.status_code, 200, response.content)
                hits = response.json()['hits']
                self.assertTrue(hits)
                self.assertEqual(hits[0]['material_id'], task.material_id)
                self.assertTrue(hits[0]['download_url'])

    def test_miss_is_reported_not_invented(self):
        self.index_lecture()
        response = self.client.get(f'/api/courses/{self.course.pk}/knowledge/search/', {'q': '太阳系有几颗行星', 'mode': 'keyword'})
        self.assertEqual(response.json()['hits'], [])
        self.assertTrue(response.json()['answer'])

    def test_percent_and_underscore_are_literal_in_substring_fallback(self):
        self.index_lecture('普通文本 abc 没有百分号')
        for query in ('%', '_', '%%', 'a_c'):
            with self.subTest(query=query):
                self.assertEqual(keyword_search(self.course.pk, query), [])

    def test_hybrid_degrades_to_keyword_when_embedding_service_is_down(self):
        task = self.index_lecture('量子退火实验课讲义。')
        down = AsyncMock(side_effect=RuntimeErrorWithStatus('未配置嵌入模型服务'))
        with patch('core.agent_runtime.vector_search', down):
            hybrid = async_to_sync(search)(self.course.pk, '量子退火', 'hybrid', 10)
            with self.assertRaises(RuntimeErrorWithStatus):
                async_to_sync(search)(self.course.pk, '量子退火', 'vector', 10)
        self.assertEqual([h['material_id'] for h in hybrid], [task.material_id])
