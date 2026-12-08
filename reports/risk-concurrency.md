# 高风险三查：并发

用两个线程各开一个 PostgreSQL 连接，复现"同一学生重复开考并行交卷"和"两个消费者同时认领同一个索引任务"，检查结果是否只落一份。

| 项 | 内容 |
| --- | --- |
| 手段 | 脚本：Django 回归用例（`TransactionTestCase`，真实 PostgreSQL 事务），共 2 项 |
| 对象 | 测验重复开考、并行人工交卷；资料索引任务重复认领 |
| 判据 | 同一学生两次开考得到同一份答卷；两次交卷都返回 200，且只写一个评分版本；两个认领方只有一方成功。依据 [QZ-004](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 和第 8 课的重复投递判据 |
| 机制 | 测验以测验行和答卷行协调状态转换；索引以事务内任务行认领协调消费者 |
| 用例 | `core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade`；`core.test_index_tasks.IndexTaskTests.test_parallel_claims_do_not_duplicate_execution` |

前置条件：仓库根目录已有 `.env`（`python3 scripts/setup_local.py`），`db` 容器可用（`docker compose up -d db`），`backend` 镜像已构建（`docker compose build backend`）。用例要求 PostgreSQL，不用 SQLite。

```sh
docker compose run --rm -v "$PWD/backend/core:/app/core:ro" backend python manage.py test core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade core.test_index_tasks.IndexTaskTests.test_parallel_claims_do_not_duplicate_execution --noinput -v 2
echo exit=$?
```

预期：输出列出上面 2 个用例，各为 `ok`，末尾 `Ran 2 tests` 与 `OK`，`exit=0`。

## 已知限制

- 两个线程只证明这两处没有重复执行，不能推出系统并发容量；容量数据见 [bench.md](bench.md)。

## 状态

2026-11-28 在本机运行，本节 2 个用例通过；当时与测验截止回归合并执行，整体退出码 0，未保存终端输出。2026-12-03 在 `a375de7` 上，并发、事务、权限三份共 6 项（各 2 项）在独立 PostgreSQL 项目上通过，退出 0（见 [演示复跑清单](../docs/demo.md) 的本机预演记录）。命令已去掉 `--no-deps`（用例需要 `db` 容器，`run` 会自动拉起）。去掉后的复跑结果见文末“复跑记录”；另一名成员的独立复跑待做。

## 复跑记录

2026-12-08，基于 `c506b3f`（`backend/core/` 代码未变），Ubuntu 主机，本节命令原样执行：`Ran 2 tests in 4.987s`，`OK`，`exit=0`。其他成员的独立复跑记录尚无。
