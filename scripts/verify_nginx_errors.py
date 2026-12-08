"""SEC-005：nginx 自己产生的错误返回 JSON 且不带版本号。需要 `make up` 已启动。

    python3 scripts/verify_nginx_errors.py                # 400、413、414、404 与 Server 头
    python3 scripts/verify_nginx_errors.py --outage       # 另外停止 backend 约 15 秒，验证 502/503/504 的 JSON（公网演示会短暂不可用）
"""
import argparse
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

FAILED = []


def check(name, condition, detail=''):
    print(('PASS  ' if condition else 'FAIL  ') + name + (f'  {detail}' if detail else ''))
    if not condition:
        FAILED.append(name)


def http(base, path, data=None, method=None, timeout=20):
    request = urllib.request.Request(base + path, data=data, method=method)
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
        return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), error.read()


def is_json_error(body):
    try:
        return isinstance(json.loads(body).get('error'), str)
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base', default='http://localhost:5174')
    parser.add_argument('--outage', action='store_true')
    args = parser.parse_args()
    host, port = args.base.split('//')[1].split(':')[0], int(args.base.rsplit(':', 1)[1])

    status, headers, body = http(args.base, '/health/live/')
    check('Server 头不带版本号', headers.get('Server', '').lower() == 'nginx', f"Server: {headers.get('Server')}")

    status, headers, body = http(args.base, '/')
    lower = {k.lower(): v for k, v in headers.items()}
    check('页面带防嵌套与嗅探头', lower.get('x-frame-options') == 'DENY' and lower.get('x-content-type-options') == 'nosniff'
          and "frame-ancestors 'none'" in lower.get('content-security-policy', ''), str({k: lower.get(k) for k in ('x-frame-options', 'x-content-type-options', 'content-security-policy')}))
    status, headers, body = http(args.base, '/api/courses/')
    check('/api/ 的安全头只出现一份', status == 401 and len([k for k in headers if k.lower() == 'x-frame-options']) == 1, f'{status}')

    status, headers, body = http(args.base, '/api/' + 'a' * 9000)
    check('414 超长地址返回 JSON', status == 414 and is_json_error(body), f'{status} {body[:60]!r}')

    status, headers, body = http(args.base, '/api/courses/', data=b'0' * (53 * 1024 * 1024), method='POST', timeout=60)
    check('413 请求体过大返回 JSON', status == 413 and is_json_error(body), f'{status} {body[:60]!r}')

    with socket.create_connection((host, port), timeout=10) as sock:
        sock.sendall(b'GET /health/live/ HTTP/1.1\r\nHost: x\r\nBad Header Line\r\n\r\n')
        raw = sock.recv(4096).decode('utf-8', 'replace')
    check('400 非法请求返回 JSON', raw.startswith('HTTP/1.1 400') and '"error"' in raw, raw.split('\r\n')[0])

    status, headers, body = http(args.base, '/api/no-such-route/')
    check('/api/ 下的 404 返回 JSON', status == 404 and is_json_error(body), f'{status} {body[:60]!r}')

    if args.outage:
        subprocess.run(['docker', 'compose', 'stop', 'backend'], check=True, capture_output=True)
        try:
            time.sleep(3)
            status, headers, body = http(args.base, '/api/courses/')
            check('后端停止时 /api/ 返回 JSON（502/503/504）', status in (502, 503, 504) and is_json_error(body), f'{status} {body[:60]!r}')
        finally:
            subprocess.run(['docker', 'compose', 'start', 'backend'], check=True, capture_output=True)
            for _ in range(60):
                try:
                    if http(args.base, '/health/live/')[0] == 200:
                        break
                except Exception:
                    pass
                time.sleep(2)
            print('backend restarted')
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
