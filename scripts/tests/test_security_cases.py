import json
from pathlib import Path
import unittest

CASES = Path(__file__).resolve().parents[2] / 'apitest' / 'cases' / 'security-negative.json'


class SecurityCaseFileTests(unittest.TestCase):
    def test_every_case_has_precondition_action_expectation_and_all_three_classes_exist(self):
        data = json.loads(CASES.read_text(encoding='utf-8'))
        self.assertEqual(data['schema_version'], 1)
        ids = [c['id'] for c in data['sql']] + [data['xss']['id']] + data['csrf']
        self.assertTrue(any(i.startswith('SQL') for i in ids) and any(i.startswith('XSS') for i in ids) and any(i.startswith('CSRF') for i in ids))
        self.assertEqual(set(ids), set(data['specs']))
        for case_id in ids:
            for key in ('前置条件', '操作', '期望'):
                self.assertTrue(data['specs'][case_id].get(key, '').strip(), f'{case_id} missing {key}')


if __name__ == '__main__':
    unittest.main()
