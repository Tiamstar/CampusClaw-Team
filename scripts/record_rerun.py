"""Run the verification commands and write a dated Markdown record with real exit codes.

    python3 scripts/record_rerun.py --who "<执行人姓名>"                # make risk、make check、make check-security
    python3 scripts/record_rerun.py --who "<执行人姓名>" --commands "make risk"

Whoever runs it signs the record with --who; the script never invents results. Prerequisite: `make prepare`
(and gitleaks / pip-audit on PATH for make check-security).
"""
import argparse
import datetime
import platform
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANSI = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')


def sh(command):
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, shell=isinstance(command, str)).stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--who', required=True, help='执行人姓名，写进记录')
    parser.add_argument('--commands', nargs='*', default=['make risk', 'make check', 'make check-security'])
    parser.add_argument('--tail', type=int, default=15, help='每条命令保留输出的最后几行')
    parser.add_argument('--output')
    args = parser.parse_args()
    started = datetime.datetime.now(datetime.timezone.utc)
    sha = sh(['git', 'rev-parse', '--short', 'HEAD'])
    dirty = bool(sh(['git', 'status', '--porcelain']))
    output = Path(args.output) if args.output else ROOT / 'reports' / f'rerun-{started:%Y%m%d}-{sha}.md'
    lines = [f'# 复跑记录 {started:%Y-%m-%d}', '',
             '| 字段 | 内容 |', '| --- | --- |',
             f'| 执行人 | {args.who} |',
             f'| 开始时间 | {started:%Y-%m-%d %H:%M:%S} UTC |',
             f'| 提交 | `{sha}`，分支 `{sh(["git", "branch", "--show-current"])}`，工作区{"有未提交改动" if dirty else "干净"} |',
             f'| 环境 | {platform.platform()}；{sh("docker --version")}；Node {sh("node --version")}；Python {platform.python_version()} |',
             '', '以下每条命令都在本机原样执行，退出码与输出末尾直接取自终端，脚本没有改写。', '']
    failed = False
    for command in args.commands:
        begin = time.monotonic()
        result = subprocess.run(command, cwd=ROOT, shell=True, capture_output=True, text=True)
        seconds = time.monotonic() - begin
        tail = ANSI.sub('', (result.stdout + result.stderr)).strip().splitlines()[-args.tail:]
        failed |= result.returncode != 0
        lines += [f'## `{command}`', '', f'退出码 {result.returncode}，耗时 {seconds:.0f} 秒。', '', '```text', *tail, '```', '']
        print(f'{command}: exit {result.returncode} ({seconds:.0f}s)', flush=True)
    output.write_text('\n'.join(lines), encoding='utf-8')
    print('written', output.relative_to(ROOT) if output.is_relative_to(ROOT) else output)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
