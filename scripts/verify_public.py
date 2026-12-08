"""Walk the four demo steps against a deployed address (public tunnel or local).

Usage:
    python3 scripts/verify_public.py --base https://<tunnel>.trycloudflare.com --creds /path/to/accounts.txt

The credentials file has one line per account in the form `role: email / password`
for teacher, student_a and student_b, plus a line `课程A id=<n>`. It stays outside the repository.
Prints one line per step and exits non-zero if any expectation fails.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import quote


def call(base, method, path, token=None, body=None, headers=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(base + path, data=data, method=method)
    if body is not None:
        request.add_header('Content-Type', 'application/json')
    if token:
        request.add_header('Authorization', 'Bearer ' + token)
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read() or b'null')
    except urllib.error.HTTPError as error:
        raw = error.read()
        try:
            return error.code, json.loads(raw)
        except ValueError:
            return error.code, raw.decode('utf-8', 'replace')[:80]


def read_creds(path):
    text = open(path, encoding='utf-8').read()
    accounts = {m[0]: (m[1], m[2]) for m in re.findall(r'(\w+): (\S+) / (\S+)', text)}
    course = int(re.search(r'课程A id=(\d+)', text).group(1))
    return accounts, course


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', required=True)
    parser.add_argument('--creds', required=True)
    args = parser.parse_args()
    base = args.base.rstrip('/')
    accounts, course = read_creds(args.creds)
    failures = []

    def expect(label, actual, wanted, detail=''):
        ok = actual == wanted
        print(f'{"ok  " if ok else "FAIL"} {label}: {actual}{" " + str(detail) if detail else ""}')
        if not ok:
            failures.append(label)

    print('base', base)
    code, _ = call(base, 'GET', '/health/')
    expect('health', code, 200)
    tokens = {}
    for role, (email, password) in accounts.items():
        code, body = call(base, 'POST', '/api/auth/login/', body={'email': email, 'password': password})
        expect(f'1 login {role}', code, 200)
        tokens[role] = body['access'] if code == 200 else None

    code, body = call(base, 'GET', f'/api/courses/{course}/knowledge/search/?q={quote("量子")}&mode=hybrid', tokens['student_a'])
    hits = body.get('hits', []) if isinstance(body, dict) else []
    expect('search hybrid', code, 200, f'hits={len(hits)} first={hits[0]["title"] if hits else None}')
    expect('search has source', bool(hits), True)

    due = (datetime.now(timezone.utc) + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    code, assignment = call(base, 'POST', f'/api/courses/{course}/assignments/', tokens['teacher'],
                            {'title': '公网演示作业 ' + time.strftime('%H:%M:%S'), 'due_at': due})
    expect('teacher creates assignment', code, 201)
    aid = assignment['id']
    request = urllib.request.Request(f'{base}/api/assignments/{aid}/submit/', method='POST',
                                     data=b'text_content=public-demo')
    request.add_header('Authorization', 'Bearer ' + tokens['student_a'])
    request.add_header('Idempotency-Key', f'public-{aid}-{int(time.time())}')
    request.add_header('Content-Type', 'application/x-www-form-urlencoded')
    with urllib.request.urlopen(request, timeout=30) as response:
        status, submitted = response.status, json.loads(response.read())
    expect('2 submit', status, 202, 'task_id=' + str(submitted.get('task_id'))[:8] + '…')

    seen = []
    for _ in range(40):
        code, task = call(base, 'GET', f'/api/submission-tasks/{submitted["task_id"]}/', tokens['student_a'])
        if not seen or seen[-1] != task.get('status'):
            seen.append(task.get('status'))
        if task.get('status') in ('succeeded', 'failed'):
            break
        time.sleep(0.5)
    expect('3 poll', seen[-1], 'succeeded', '→'.join(seen))

    code, body = call(base, 'GET', f'/api/assignments/{aid}/', tokens['student_b'])
    expect('4 cross-class assignment', code, 404, body)
    code, other = call(base, 'GET', '/api/assignments/99999999/', tokens['student_b'])
    expect('4 nonexistent assignment', code, 404, other)
    expect('4 same body as nonexistent', body, other)
    code, _ = call(base, 'GET', '/admin/')
    if 'trycloudflare.com' in base:
        expect('/admin/ via tunnel', code, 404)
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
