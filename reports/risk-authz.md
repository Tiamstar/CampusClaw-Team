# 高风险三查：权限

用真实签名的教师、同班学生和外部账号 JWT 调用接口；另在"提示生成"与"工具执行"之间撤销成员资格，检查工具是否被拒。

| 项 | 内容 |
| --- | --- |
| 手段 | 脚本：Django 回归用例，共 2 项 |
| 对象 | 资料索引任务详情、教师写接口、工具执行授权。第 9 课跨班讲义和检索的历史证据见 [security-fix-log.md](security-fix-log.md) |
| 判据 | 任课教师读任务 200，且 GET 不触发模型；同班学生查任务或直接重建为 403；外班账号查任务为 404；撤权后的工具执行被拒并留下审计 |
| 机制 | 按具体课程的 Membership 与角色判定；工具执行前再次取权限 |
| 用例 | `core.test_index_tasks.IndexTaskTests.test_authorization_get_is_readonly_and_student_sees_no_task_metadata`；`core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution` |

前置条件：同 [risk-concurrency.md](risk-concurrency.md)：`.env`、`db` 容器、`backend` 镜像。

```sh
docker compose run --rm -v "$PWD/backend/core:/app/core:ro" backend python manage.py test core.test_index_tasks.IndexTaskTests.test_authorization_get_is_readonly_and_student_sees_no_task_metadata core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution --noinput -v 2
echo exit=$?
```

预期：2 个用例各为 `ok`，`Ran 2 tests`，`OK`，`exit=0`。

## 已知限制

- 只覆盖列出的入口和撤权时点；其他入口的权限由各自模块的回归用例覆盖（如 `test_baseline_security.py`、`test_homework.py`）。

## 状态

2026-11-28 在本机运行，本节 2 个用例通过；当时与测验截止回归合并执行，整体退出码 0，未保存终端输出。2026-12-03 在 `a375de7` 上，并发、事务、权限三份共 6 项（各 2 项）在独立 PostgreSQL 项目上通过，退出 0（见 [演示复跑清单](../docs/demo.md) 的本机预演记录）。命令已去掉 `--no-deps`（用例需要 `db` 容器，`run` 会自动拉起）。去掉后的复跑结果见文末“复跑记录”；另一名成员的独立复跑待做。

## 复跑记录

2026-12-08，基于 `c506b3f`（`backend/core/` 代码未变），Ubuntu 主机，本节命令原样执行：`Ran 2 tests in 3.412s`，`OK`，`exit=0`。其他成员的独立复跑记录尚无。
