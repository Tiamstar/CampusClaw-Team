## Context

个人项目 v0.1.0 提供账号、课程、讲义索引、Agent 与 MCP，已有 `Course` 与 `Membership` 作为隔离边界。本 change 不重做业务，只补齐三类缺口：请求边界、可重复运行、可复查的检查证据。来源与技术栈见 `docs/history/baseline-v0.1.0.md`。

## Goals / Non-Goals

- 目标：BASE-001 至 BASE-004 四条 Requirement 全部可由测试或脚本判定。
- 非目标：见 `proposal.md` 的 Non-goals。

## Decisions

1. **班级隔离在服务端数据访问层校验。** 课程资源的列表与按 ID 访问都先查 `Membership`；工具执行时再次查询线程所有者、线程状态与课程成员资格（`agent_runtime.py` 的 `_execute_authorized` 调用 `skill_runtime.assert_runtime_current`），不信任对话准备阶段的结果。备选：只在发起对话时校验一次。放弃原因：成员被移出课程后，已准备好的工具调用仍能读取讲义，`test_revocation_between_prompt_and_tool_execution` 复现了该问题。
2. **Agent 接口在业务处理前解析并校验 JSON。** 数组、`null`、损坏 JSON 一律 400，不创建线程。备选：由各视图自行捕获异常。放弃原因：原代码正是因为分散处理，导致数组体 500、损坏体反而 201。
3. **索引写操作限定 POST。** GET 返回 405，不触发外部模型调用。备选：保留 GET 并加二次确认。放弃原因：GET 应无副作用，爬虫或预取也会触发付费调用。
4. **就绪与存活分开。** `/health/` 做 `SELECT 1`，失败返回 503 且响应不含数据库异常原文；`/health/live/` 只表示进程存活。备选：单个健康接口。放弃原因：数据库短暂故障时容器编排会误判进程需重启。
5. **审计只记元数据。** `AuditEvent` 保存 `actor_id`、`course_id`、`action`、`object_ref`、`status`、`request_id`、`skill_id`、`duration_ms`、`tokens`，不存请求体；拒绝请求同样记录，匿名请求的 `actor_id` 为空。模型用量未采集时 `tokens` 为 null。七列审计的完整要求见 `establish-course-foundation` 的 SEC-003。备选：记录请求体便于排错。放弃原因：请求体含作业内容与密码，落库后扩大泄露面。
6. **合成夹具必须显式选择。** `seed_acceptance --allow-synthetic-fixtures` 且环境变量提供强密码才执行；库内已有账号但无导入回执时拒绝；用数据库锁保证并发只导入一套；重复执行返回原清单，不重置密码或人工修改。备选：迁移时自动灌入演示数据。放弃原因：会污染真实教学库。
7. **事务边界。** 夹具导入在一个数据库事务内，失败时数据库与导入回执一起回滚；媒体文件写入不在事务内，失败后可能残留合成文件，这是已知限制而不是原子文件写入。
8. **依赖与配置。** 后端、MCP、沙箱各自使用 `requirements.lock`，前端使用 `npm ci`；`scripts/setup_local.py` 用 `secrets` 生成本地凭据写入 `.env`（权限 600），已有 `.env` 不覆盖。
9. **演示模式用哈希向量，不冒充语义检索。** `MODEL_PROVIDER` 为 `mock`（或空）且嵌入服务三项配置缺失时，`embed_texts` 返回由词与字二元组特征哈希得到的 2048 维归一化向量，模型名为 `MOCK_EMBEDDING_MODEL`；配置了真实提供方却缺嵌入服务时仍抛“未配置嵌入模型服务”。混合检索在向量检索失败时只返回关键字结果，纯向量模式照常报错（接口层 503）。关键字检索对短中文查询退到子串匹配，`%` 与 `_` 转义为字面量。检索参数含 NUL 字符在 `agent_runtime.search` 入口抛 `ValueError`，接口转为 400（PostgreSQL 不接受 NUL）。备选：mock 模式下直接跳过建索引。放弃原因：空环境无法演示“上传讲义后带来源检索”主路径；备选：mock 模式返回随机向量。放弃原因：结果不可复现，测试不可判定。

## Risks / Trade-offs

- 本地门禁依赖 Docker 与 Gitleaks，CI 配置存在，仓库于 2026-12-08 转到新账号后尚无运行，门禁是否生效缺少云端证据。（2026-12-09 更新：远端已有 4 次成功运行。）
- 哈希向量只反映字面重叠，不代表语义相似；演示环境的检索质量不能作为真实效果的证据。
- 合成夹具的文件存储非事务，失败后需人工清理 `uploads` 卷。
- `/health/` 同时给容器健康检查和前端代理使用，数据库故障会让前端容器也变为 unhealthy。

## Migration Plan

- `0007_baseline_audit`：新增 `AuditEvent` 表，向前兼容；回滚方式为 `python manage.py migrate core 0006` 后删除该表，已记录的审计会丢失，生产环境应先备份。
- `0023_acceptancefixtureset`：新增夹具回执表，回滚同理。
- 无数据回填。

## Open Questions

- 另一位成员冷启动复现只有组员陈述，原始输出缺失（见 `tasks.md` 1.6 与 `reports/acceptance-independent-rerun.md`）；是否补录由全组决定。
- main 分支保护何时由仓库所有者启用，见 `tasks.md` 5.3 与 `establish-course-foundation` 的 DLV-003。（2026-12-09 更新：已启用，规则项未入库。）
