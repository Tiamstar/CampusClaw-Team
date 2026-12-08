# 审核记录 01：定时任务故障隔离

审的是 `backend/core/management/commands/scan_forum_reminders.py`：论坛提醒扫描抛异常时，后面四项扫描（自动交卷、复习计划、诊断报告、图谱恢复）被跳过，同一故障会连续影响多个扫描周期。规约依据 [QZ-004 幂等交卷与服务端截止](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md)。

| 项 | 内容 |
| --- | --- |
| 审核日期 | 2026-11-28 |
| 手段来源 | AI 自审（Codex 读命令入口）+ 脚本（Django 回归用例，有红有绿） |
| 缺陷版本 | `6883d5d`，`scan_forum_reminders.py` 第 21-30 行：五项扫描放在同一个 `try` 里 |
| 修复提交 | `4dcd605`（2026-11-28），合入主干的合并提交 `a375de7`（2026-11-30，陈志康） |
| 新增用例 | `backend/core/test_scheduled_tasks.py` 的 `test_forum_failure_does_not_skip_other_tasks_in_loop`、`test_one_shot_reports_failure_to_caller`（随 4dcd605 入库） |

## 审核条目

| 手段 | 查了什么 | 判据 | 结果 |
| --- | --- | --- | --- |
| AI 自审 | 命令入口：`--loop` 常驻模式下一次扫描异常对其余扫描的影响 | 论坛扫描抛 `RuntimeError` 后，`expire_attempts`、`scan_review_tasks`、`scan_diagnostics`、图谱恢复各被调用一次 | 缺陷成立：旧版 `expire_attempts` 调用 0 次。修复后每项扫描独立 `try`，常驻模式只记录阶段名和异常类型 |
| AI 自审 | 单次执行（无 `--loop`）的失败语义 | 异常仍向调用方抛出，退出码非 0，运维脚本能发现 | 保留：`test_one_shot_reports_failure_to_caller` 通过 |
| AI 自审 | 日志隐私 | 错误日志只含阶段名与异常类型，不含异常消息 | `Forum reminder scan failed: RuntimeError`，用例断言异常消息 `private detail` 不出现 |
| AI 自审 | 事务与幂等 | 不改自动交卷的事务；仍采用最后一次成功保存的答案 | 未改动，幂等性依赖原测验服务 |
| AI 自审 | 资源 | 逐任务调用 `close_old_connections()` 的连接清理成本 | 每任务一次清理，无新增查询、无迁移 |
| 脚本 | 回归用例红绿 | 旧版挂载同一用例：2 项中 1 项失败，退出码 1；修复版：2 项通过，退出码 0 | 红：1 失败，`expire_attempts` 期望 1 次实际 0 次，退出 1。绿：2 项通过，退出 0（2026-12-03 本机复跑，见 [演示复跑清单](../docs/demo.md) 的本机预演记录） |

## 人工确认与交叉评审

- 人工确认补的用例或规则：无单独记录。仓库里没有"作者逐条核对后补一条规则"的条目；两个回归用例由修复提交 `4dcd605` 一并加入。
- 交叉评审：`a375de7` 由另一位成员（陈志康）合入，提交信息写"Locally verified with the full project gate and browser acceptance"。仓库里没有书面评审意见，评审讨论如在 GitHub 上需另行补链接。

## 已知限制

- 五项扫描仍顺序执行，某一项长期阻塞或进程退出会延迟后续任务。

## 复跑

前置条件：已 `python3 scripts/setup_local.py` 生成 `.env`，`db` 容器可启动，`backend` 镜像已构建。红绿对照的完整命令（旧版挂载、退出码打印）见 [gate-red-green.md](gate-red-green.md)。只跑当前版：

```sh
docker compose run --rm --no-deps -v "$PWD/backend/core:/app/core:ro" backend python manage.py test core.test_scheduled_tasks --noinput
echo exit=$?
```

预期：`Ran 2 tests`，`OK`，`exit=0`。

## 状态

本机红绿已复跑。尚无另一名成员从干净目录独立复跑的记录（模板见 [docs/demo.md](../docs/demo.md) 第 4 节）。
