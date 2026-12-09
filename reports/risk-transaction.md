# 高风险三查：事务

在资料上传已插入任务后注入数据库写入异常，在索引重建时注入新向量持久化异常，检查业务记录是否一起回滚、旧索引是否保留。

| 项 | 内容 |
| --- | --- |
| 手段 | 脚本：Django 回归用例（故障注入），共 2 项 |
| 对象 | 资料、附件元数据、后台任务和索引状态的事务边界；重建失败时的旧索引保护 |
| 判据 | 上传异常后四种业务记录均回滚，媒体目录没有残留文件；同一请求键随后可重新上传并受理为 202，重复处理只执行一次；重建失败时保留旧片段并记录失败 |
| 机制 | 上传入口和入队共享 PostgreSQL 事务，异常时显式补偿删除文件 |
| 用例 | `core.test_index_tasks.IndexTaskTests.test_upload_rolls_back_material_file_and_task_when_enqueue_fails`；`core.test_index_tasks.IndexTaskTests.test_failed_rebuild_keeps_old_chunks_and_atomic_persist_rolls_back` |

前置条件：同 [risk-concurrency.md](risk-concurrency.md)：`.env`、`db` 容器、`backend` 镜像。

```sh
docker compose run --rm -v "$PWD/backend/core:/app/core:ro" backend python manage.py test core.test_index_tasks.IndexTaskTests.test_upload_rolls_back_material_file_and_task_when_enqueue_fails core.test_index_tasks.IndexTaskTests.test_failed_rebuild_keeps_old_chunks_and_atomic_persist_rolls_back --noinput -v 2
echo exit=$?
```

预期：2 个用例各为 `ok`，`Ran 2 tests`，`OK`，`exit=0`。

## 已知限制

- 进程被突然终止，或存储删除本身失败时，仍可能遗留文件。
- "处理函数重复调用只执行一次"是函数级检查；真实停机恢复的证据见 [资料索引交付](../docs/features/materials.md)。

## 状态

2026-11-28 在本机运行，本节 2 个用例通过；当时与测验截止回归合并执行，整体退出码 0，未保存终端输出。2026-12-03 在 `a375de7` 上，并发、事务、权限三份共 6 项（各 2 项）在独立 PostgreSQL 项目上通过，退出 0（见 [演示复跑清单](../docs/demo.md) 的本机预演记录）。命令已去掉 `--no-deps`（用例需要 `db` 容器，`run` 会自动拉起）。去掉后的复跑结果见文末“复跑记录”；另一名成员的独立复跑待做。

## 复跑记录

2026-12-08，基于 `c506b3f`（`backend/core/` 代码未变），Ubuntu 主机，本节命令原样执行：`Ran 2 tests in 4.229s`，`OK`，`exit=0`。其他成员的独立复跑记录尚无。
