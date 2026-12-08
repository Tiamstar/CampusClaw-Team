"""setup_local.py must never touch an existing .env. All work happens in a temporary ROOT."""
import contextlib
import io
import runpy
import shutil
import stat
import tempfile
import unittest
from pathlib import Path

REAL_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REAL_ROOT / 'scripts' / 'setup_local.py'
SECRETS = ['DJANGO_SECRET_KEY', 'POSTGRES_PASSWORD', 'MCP_CAMPUS_TOKEN', 'SANDBOX_TOKEN']


class SetupLocalTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # The script derives ROOT from its own location (parents[1]), so run a copy inside the sandbox tree.
        self.root = Path(folder.name)
        (self.root / 'scripts').mkdir()
        shutil.copy(SCRIPT, self.root / 'scripts' / 'setup_local.py')
        shutil.copy(REAL_ROOT / '.env.example', self.root / '.env.example')
        self.target = self.root / '.env'

    def run_script(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            runpy.run_path(str(self.root / 'scripts' / 'setup_local.py'), run_name='__main__')
        return out.getvalue()

    def test_existing_env_is_preserved_byte_for_byte(self):
        original = b'DJANGO_SECRET_KEY=mine\r\nCUSTOM=1\n'
        self.target.write_bytes(original)
        self.target.chmod(0o640)
        before = self.target.stat()
        output = self.run_script()
        self.assertEqual(output.strip(), 'Existing .env preserved.')
        self.assertEqual(self.target.read_bytes(), original)
        self.assertEqual(self.target.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o640)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ['.env', '.env.example', 'scripts'])

    def test_empty_existing_env_is_still_not_overwritten(self):
        self.target.write_text('', encoding='utf-8')
        self.assertIn('preserved', self.run_script())
        self.assertEqual(self.target.read_text(encoding='utf-8'), '')

    def test_missing_env_is_created_private_with_random_secrets_and_no_secret_printed(self):
        output = self.run_script()
        self.assertIn('Created .env', output)
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o600)
        values = dict(line.split('=', 1) for line in self.target.read_text(encoding='utf-8').splitlines()
                      if '=' in line and not line.startswith('#'))
        for key in SECRETS:
            self.assertGreaterEqual(len(values[key]), 40, key)
            self.assertNotIn(values[key], output)
        self.assertEqual(len({values[key] for key in SECRETS}), len(SECRETS))
        # A second run is now the preserved path and keeps those exact secrets.
        created = self.target.read_bytes()
        self.assertIn('preserved', self.run_script())
        self.assertEqual(self.target.read_bytes(), created)

    def test_real_env_is_not_touched_by_these_tests(self):
        real = REAL_ROOT / '.env'
        before = real.read_bytes() if real.exists() else None
        self.run_script()
        self.assertEqual(real.read_bytes() if real.exists() else None, before)


if __name__ == '__main__':
    unittest.main()
