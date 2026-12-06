import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'setup_production.py'
spec = importlib.util.spec_from_file_location('production_config', SCRIPT)
production = importlib.util.module_from_spec(spec)
spec.loader.exec_module(production)


class ProductionConfigTests(unittest.TestCase):
    def test_existing_configuration_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env.production'
            path.write_text('existing-private-config', encoding='utf-8')
            with self.assertRaises(FileExistsError):
                production.create_config(path, 'campus.example.com', 'ops@example.com')
            self.assertEqual(path.read_text(encoding='utf-8'), 'existing-private-config')

    def test_new_credentials_never_reuse_local_values(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / f'.env.production-{i}' for i in range(2)]
            for path in paths:
                production.create_config(path, 'campus.example.com', 'ops@example.com')
            configs = [dict(line.split('=', 1) for line in p.read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')) for p in paths]
            for key in ['DJANGO_SECRET_KEY', 'POSTGRES_PASSWORD', 'MCP_CAMPUS_TOKEN', 'SANDBOX_TOKEN']:
                self.assertGreaterEqual(len(configs[0][key]), 50)
                self.assertNotEqual(configs[0][key], configs[1][key])
            self.assertEqual(configs[0]['PUBLIC_HOST'], 'campus.example.com')

    def test_hostname_and_email_injection_rejected_before_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '.env.production'
            for host in ['https://example.com', 'x.test:443', 'x.test/route', '*.test', 'x.test\nINJECT=1', '127.0.0.1', 'bad..test', '-bad.test']:
                with self.subTest(host=host), self.assertRaises(ValueError):
                    production.create_config(path, host, 'ops@example.com')
            for email in ['x@example.com\nINJECT=1', 'a@x.test }', '${ENV}@x.test', 'x@-bad.test']:
                with self.subTest(email=email), self.assertRaises(ValueError):
                    production.create_config(path, 'campus.example.com', email)
            self.assertFalse(path.exists())


    @unittest.skipUnless(shutil.which('docker'), 'Docker Compose is required for config rendering')
    def test_workers_share_backend_image_within_each_compose_project(self):
        root = SCRIPT.parents[1]
        workers = ('forum-worker', 'index-worker', 'exam-worker', 'coursework-worker', 'skill-monitor')
        env = {key: value for key, value in os.environ.items() if not key.startswith('COMPOSE_')}
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / 'compose.env'
            production.create_config(config, 'campus.example.com', 'ops@example.com')
            for project, production_overlay in [('campusclaw-team', False), ('isolated-review', False),
                                                ('production-review', True)]:
                with self.subTest(project=project):
                    command = ['docker', 'compose', '--env-file', str(config), '-p', project,
                               '-f', 'docker-compose.yml']
                    if production_overlay:
                        command.extend(['-f', 'deploy/compose.production.yml'])
                    output = subprocess.check_output(
                        [*command, 'config', '--format', 'json'], cwd=root, env=env, text=True,
                    )
                    services = json.loads(output)['services']
                    expected = f'{project}-backend'
                    self.assertEqual(services['backend']['image'], expected)
                    self.assertEqual({services[worker]['image'] for worker in workers}, {expected})
