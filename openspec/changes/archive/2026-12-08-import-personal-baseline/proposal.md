## Why

小组需要一个可追溯、可在空环境复现的起点：教师和学生能在课程班级内使用的讲义检索与助手对话，开发者能用一条命令得到同样的运行环境和检查结果。个人项目 v0.1.0 已具备账号、课程、Agent 与 MCP，但缺请求边界校验、安全回归和交付检查，直接继续开发会把这些缺陷带进后续所有 change。

## What Changes

- 导入个人项目固定提交 `5fb4aa7af535e5b0be463e8c4e4ad4584098c2af` 的源码，保留小组规约与历史。
- 修复三个已发现缺陷：非法 JSON 导致 500 或脏数据、GET 触发索引重建、工具执行时不复查课程成员资格。
- 增加请求号、被拒请求审计（审计字段以 `AuditEvent` 模型为准）、存活与就绪检查、随机本地配置脚本、依赖锁文件。
- 演示模式（`MODEL_PROVIDER=mock` 且未配嵌入服务）下，讲义用确定性哈希向量建索引；嵌入服务不可用时混合检索降级为关键字，关键字检索对短中文查询有子串兜底；检索参数含 NUL 字符返回 400。
- 提供统一检查入口 `python scripts/check.py`（含 `--security`）、`make check` / `make check-security`、CI 工作流和交付冒烟脚本 `scripts/smoke.py`。
- 提供显式选择才执行的合成验收夹具命令 `seed_acceptance`，供队友在空库上交叉验收。

## Non-goals

- 不实现完整课程主路径（作业批改、错题、测验、论坛等），由 `establish-course-foundation` 及后续 change 承担。
- 不做公网部署、HTTPS、容量基准与 CI 分支保护，见 `establish-course-foundation` 的 DLV-001、DLV-002、DLV-003。
- 不连接真实模型或邮件完成验收；检查与冒烟默认使用 mock 模型。
- 不迁移个人项目的运行数据、本地配置与密钥。
- 不改变 Vue 3、Django、PostgreSQL/pgvector 技术栈。
- 本学期未实现，已移出：无（逐条对照代码后，BASE-001 至 BASE-004 的 Requirement 与 Scenario 均已实现；未完成的只有 `tasks.md` 中的 CI 远端运行与分支保护任务，它们不是本 change 的 Requirement）。

## Capabilities

### New Capabilities

- `baseline-delivery`：来源可追溯、空环境可启动、请求与工具授权边界、检查与冒烟证据。

### Modified Capabilities

无。

## Impact

- 代码：`backend/core/agent_views.py`、`agent_runtime.py`、`audit.py`、`health.py`、`management/commands/seed_acceptance.py`、`acceptance_seed.py`（检索降级与演示向量在 `agent_runtime.py` 的 `mock_embedding`、`search`、`keyword_search`）；`scripts/check.py`、`scripts/setup_local.py`、`scripts/smoke.py`；`.github/workflows/baseline.yml`；`Makefile`。
- 接口：新增 `GET /health/`（就绪）与 `GET /health/live/`（存活）；索引重建接口限定 POST。
- 数据：迁移 `0007_baseline_audit` 新增 `AuditEvent` 表；`seed_acceptance` 另有迁移 `0023_acceptancefixtureset` 保存导入回执。
- 文档：`docs/history/baseline-v0.1.0.md`、`README.md`。
- 风险：仓库已于 2026-12-08 转到新账号，转移后 CI 尚无运行，门禁只在本地执行过；分支保护需所有者设置；见 `tasks.md` 第 5 节。（2026-12-09 更新：CI 已有 4 次成功运行，分支保护已由所有者启用，规则项未入库。）
