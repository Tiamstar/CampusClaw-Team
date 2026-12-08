"""FND-005 整机演练：停止 coursework-worker 后提交作业，任务保持 pending；恢复后变为 succeeded。

    DRILL_PASSWORD=<学生密码> python3 scripts/drill_worker_outage.py --email <学生邮箱> --assignment-id <作业 ID>

学生须是该作业所在课程的学生。脚本会短暂停止并重新启动 coursework-worker，输出每一步的状态码、任务状态和时间戳。
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid


def call(base, path, token=None, data=None, form=None, headers=None):
    h = dict(headers or {})
    body = None
    if token:
        h['Authorization'] = 'Bearer ' + token
    if form is not None:
        boundary = uuid.uuid4().hex
        body = ''.join(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in form.items()).encode() + f'--{boundary}--\r\n'.encode()
        h['Content-Type'] = 'multipart/form-data; boundary=' + boundary
    elif data is not None:
        body = json.dumps(data).encode()
        h['Content-Type'] = 'application/json'
    try:
        response = urllib.request.urlopen(urllib.request.Request(base + path, data=body, headers=h), timeout=30)
        return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b'null')


def compose(*args):
    subprocess.run(['docker', 'compose', *args], check=True, capture_output=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', default='http://localhost:5174')
    parser.add_argument('--email', required=True)
    parser.add_argument('--assignment-id', type=int, required=True)
    parser.add_argument('--hold', type=int, default=20, help='worker 停止后观察的秒数')
    args = parser.parse_args()
    password = os.environ['DRILL_PASSWORD']
    status, tokens = call(args.base, '/api/auth/login/', data={'email': args.email, 'password': password})
    assert status == 200, f'login {status}'
    token = tokens['access']
    ok = True

    def step(label, condition, detail):
        nonlocal ok
        ok &= bool(condition)
        print(('PASS  ' if condition else 'FAIL  ') + f'{label}  {detail}', flush=True)

    compose('stop', 'coursework-worker')
    print(time.strftime('%H:%M:%S'), 'coursework-worker 已停止', flush=True)
    try:
        started = time.monotonic()
        status, receipt = call(args.base, f'/api/assignments/{args.assignment_id}/submit/', token,
                               form={'text_content': 'worker 停止演练'}, headers={'Idempotency-Key': 'drill-' + uuid.uuid4().hex[:12]})
        elapsed = time.monotonic() - started
        task_id = receipt.get('task_id')
        step('worker 停止时提交返回 202 与任务标识', status == 202 and task_id, f'status={status} task_id={task_id} 用时 {elapsed*1000:.0f} ms')
        time.sleep(args.hold)
        status, task = call(args.base, f'/api/submission-tasks/{task_id}/', token)
        step(f'停止 {args.hold} 秒后任务仍为 pending', status == 200 and task.get('status') == 'pending', f"status={status} task={task.get('status')}")
    finally:
        compose('start', 'coursework-worker')
        print(time.strftime('%H:%M:%S'), 'coursework-worker 已恢复', flush=True)
    final = None
    for _ in range(60):
        status, task = call(args.base, f'/api/submission-tasks/{task_id}/', token)
        final = task.get('status')
        if final in ('succeeded', 'failed'):
            break
        time.sleep(2)
    step('恢复后任务无需重新提交即变为 succeeded', final == 'succeeded', f'task={final}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
