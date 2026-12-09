# 门禁先红后绿记录

门禁要能拦住真实缺陷：同一组回归用例在缺陷版本上退出码非 0（红），在修复版本上退出码 0（绿）。本文记录一次可在本仓库复跑的红绿对照，以及 2026-11-04 导入基础版时的历史记录。

## 1 定时任务故障隔离（可复跑）

| 项 | 内容 |
| --- | --- |
| 缺陷位置 | `backend/core/management/commands/scan_forum_reminders.py`，缺陷版本 `6883d5d` 的第 20-32 行：论坛提醒、自动交卷、复习计划、诊断报告、图谱恢复五项扫描放在同一个 `try` 里（第 22-26 行），论坛扫描抛异常即跳过其余四项。这是历史缺陷，不是为演示而改坏的代码 |
| 回归用例 | `backend/core/test_scheduled_tasks.py`，2 项；用例在修复提交 `4dcd605` 加入，旧版文件里没有，红屏时只把旧版命令文件挂进容器，用例用当前版 |
| 红屏退出码 | 1。2 项中 1 项失败：论坛扫描抛 `RuntimeError` 后期望 `expire_attempts` 调用 1 次，实际 0 次 |
| 修复提交 | `4dcd605`（`scan_forum_reminders.py` 第 28-47 行：每项扫描独立 `try/except`，`--loop` 模式只记录阶段名与异常类型，单次模式仍抛出）；合并提交 `a375de7` |
| 绿屏退出码 | 0。同一命令 2 项通过 |
| 采集时间与来源 | 2026-11-28 修复时本机红绿（[review-01](review-01.md)）；2026-12-03 在 `a375de7` 上复跑（[演示复跑清单](../docs/demo.md) 的本机预演记录）；2026-12-06 在 `17cc8a5` 上复跑（[主干预演](demo-rehearsal-20261206.md) 的红绿门禁一节）。前三次为 Codex 本机，摘自这些记录；2026-12-08 为本节下方的原始输出 |

前置条件：已执行 `python3 scripts/setup_local.py` 生成 `.env`，本机可运行 Docker Compose，`backend` 镜像已构建（`docker compose build backend`）。用例是 `SimpleTestCase`，不连数据库，所以命令带 `--no-deps`、不需要先启动 `db`。在仓库根目录执行：

```sh
red_dir=$(mktemp -d)
git show 6883d5d:backend/core/management/commands/scan_forum_reminders.py > "$red_dir/scan_forum_reminders.py"
docker compose run --rm --no-deps -v "$red_dir/scan_forum_reminders.py:/app/core/management/commands/scan_forum_reminders.py:ro" backend python manage.py test core.test_scheduled_tasks --noinput
echo red_exit=$?
docker compose run --rm --no-deps backend python manage.py test core.test_scheduled_tasks --noinput
echo green_exit=$?
rm -rf "$red_dir"
```

预期：`red_exit=1`，输出含 `Ran 2 tests` 与 `FAILED`；`green_exit=0`，输出含 `Ran 2 tests` 与 `OK`。

### 2026-12-08 复跑的实际输出

基于 `c506b3f`（工作区另有未提交的文档与 Dockerfile 改动，`backend/core/` 代码未变），Ubuntu 主机，Docker 29.2.0。

红屏（缺陷版命令文件挂入容器）：

```text
Found 2 test(s).
F.
FAIL: test_forum_failure_does_not_skip_other_tasks_in_loop (core.test_scheduled_tasks.ScheduledTaskTests...)
  File "/app/core/test_scheduled_tasks.py", line 24, in test_forum_failure_does_not_skip_other_tasks_in_loop
    expire.assert_called_once_with()
AssertionError: Expected 'expire_attempts' to be called once. Called 0 times.
Ran 2 tests in 0.004s
FAILED (failures=1)
red_exit=1
```

绿屏（当前版）：

```text
Found 2 test(s).
..
Ran 2 tests in 0.009s
OK
green_exit=0
```

## 2 门禁现状

| 项 | 状态 |
| --- | --- |
| 本地门禁 | `make check`（迁移漂移、后端回归、前端测试与构建）和 `make check-security`（gitleaks、pip-audit、npm audit）；最近一次主干数字见 [report.md](../report.md) |
| CI | `.github/workflows/baseline.yml` 已写好，依次为检出、`make check`、`make check-security`、OpenSpec 校验、镜像构建、冒烟。转移前的 35 次远端运行都在几秒内被账号账单锁定阻断；仓库已于 2026-12-08 转到新账号，转移后连续 4 次运行成功（#36 至 #39，含 PR #10 和 push 到 `main` 的运行 #39），详见 [pipeline.md](pipeline.md) |
| main 分支保护 | 已由仓库所有者启用（2026-12-09 告知）；必需状态检查名称、审批人数等规则项以 GitHub Settings → Branches 为准，规则页截图未入库，仓库内无法证明具体规则 |

远端已有 4 次绿色运行，分支保护已启用但规则内容未入库，且没有 CI 上由缺陷触发的红色记录，"门禁拦截合入"这一点只有本地红绿证据。

## 3 历史：2026-11-04 导入基础版时的红绿

来源是个人项目提交 `5fb4aa7af535e5b0be463e8c4e4ad4584098c2af`。该提交不在本仓库（`git cat-file -t 5fb4aa7` 报无此对象），下面只保留当时的记录，无法在本仓库复跑，也没有对应的修复提交号。具体触发与返回值见 [security-fix-log.md](security-fix-log.md)。

- 红：把 `5fb4aa7` 导出到独立目录，用六项边界回归（审计新增的两项只在新源码上运行）。记录的输出为 `Ran 6 tests in 1.260s`、`FAILED (failures=5, errors=2)`、`EXIT_CODE=1`。失败条数多于方法数，是因为 JSON 子场景和无写入断言各自计数。
- 绿：在独立数据库上执行 `python scripts/check.py`，记录的输出为迁移漂移检查通过、`Ran 36 tests ... OK`、前端 2 个文件 20 项通过、生产构建成功、`EXIT_CODE=0`。`python scripts/check.py --security` 同日退出 0，四组 Python 锁文件审计通过、前端无高危、密钥扫描通过；中危开发依赖的处置见 [security-baseline.md](security-baseline.md)。
- 这些数字是 11-04 的快照，当前测试数量不同。
