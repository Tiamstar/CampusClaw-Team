# CampusClaw 项目报告

- **仓库与验收基线** · [CampusClaw-Team](https://github.com/Tiamstar/CampusClaw-Team)，主干 `c506b3f` 的文件与 [PR #7](https://github.com/Tiamstar/CampusClaw-Team/pull/7) 已复跑的 `7c66f8d` 一致。
- **成员分工** · 陈志康在个人项目阶段从零搭建课程基座，负责小组的后端与部署基座、主干集成和本机验证。李非凡开发前端教学流程，提交随机组卷和调度修复、跨班讲义权限调整、作业异步受理与审计串联，并整理交付仓库。[基座来源](docs/baseline-v0.1.0.md) · [合并记录](https://github.com/Tiamstar/CampusClaw-Team/pulls?q=is%3Apr+is%3Amerged)
- **使用的 Harness** · Codex，依据 [AGENTS.md](AGENTS.md) 读规约、辅助开发、自审并运行验证。
- **支撑记录目录** · [`reports/`](reports/)。
- **演示视频下载地址** · 待正式录屏上传百度网盘或北大网盘后填写。
- **提交日期** · 待实际提交课堂派时填写。

## 1. 一句话介绍

CampusClaw 将讲义检索、作业与题库测验、课程论坛、成绩册与学情分析、知识图谱与复习路径汇集在同一课程空间，AI 辅助起草批改与答疑建议，教师复核后可发布正式成绩与回复。

## 2. AI 写了什么

陈志康先在个人项目中实现认证与课程成员、讲义索引、作业提交和课程助手，小组将个人仓库的 `5fb4aa7` 定为首版基座。选题后，团队在章程中列出师生流程和验收证据，再用 OpenSpec 细化发布、复核、权限与失败路径，逐步接入测验、论坛、成绩册和知识图谱。集成自测中，X01 将 87.00 和 57.00 两条总评追溯到各自的评分版本，并核对学情与复习路径，其中一名学生为合成身份。X02 验证论坛从有出处的 AI 草稿到教师确认发布，再到相关待办关闭。交付阶段，组员通过 PR 提交和复核随机组卷、异步受理、演示审计及仓库整理。[基础版](docs/baseline-v0.1.0.md) · [项目章程](docs/project-charter.md) · [OpenSpec 变更](openspec/changes/) · [X01](reports/x01.md) · [X02](reports/x02.md)

Codex 辅助编写代码和规约，组员确认验收判据。代码与规约之外的产出包括以下五类。

- **规则文件**记录七类核查、课程权限、数据写入和交叉验收约束。[AGENTS.md](AGENTS.md#ai-代码审核)
- **接口与回归用例**覆盖安全反例、作业提交受理与状态轮询。[接口用例](apitest/cases/security-negative.json) · [后端回归](backend/core/test_homework.py) · [前端回归](frontend/tests/homework.test.ts)
- **审核与三查记录**保存发现方式、判据、实测结果和复跑命令，见第 3、4 节。[reports/](reports/)
- **压测脚本与报告**保存 k6 负载配置、三轮检索对照与查询计划。[脚本](scripts/benchmark.js) · [报告](reports/bench.md) · [原始汇总](reports/bench-summary.json)
- **验证编排与复跑说明**统一功能和安全门禁，记录启动条件与演示步骤。[Makefile](Makefile) · [检查脚本](scripts/check.py) · [README](README.md) · [演示复跑](docs/demo-rehearsal.md)

| 核查类 | 核查问题 | 检查手段与判据 |
| --- | --- | --- |
| 接口入口 | 参数、身份与班级边界是否正确？ | 通过 HTTP 和回归核对非法输入 400、未登录 401、同班讲义 200、跨班 404。[接口复测](reports/security-fix-log.md) · [演示预演](reports/demo-rehearsal-20261206.md) |
| 业务逻辑 | 作业受理、重放和复核是否符合规约？ | 对照 FND-004 回归，首次返回 202 和任务 ID，同键重放返回原任务，处理完成后仍待教师批改。[规约](openspec/changes/establish-course-foundation/specs/course-core/spec.md) · [回归](backend/core/test_homework.py) |
| 数据库操作 | 迁移是否漂移，写入失败会留下什么？ | 检查迁移漂移，模拟入队失败验证记录与文件回滚，索引重建失败应保留旧片段。[事务核查](reports/risk-transaction.md) |
| 公共函数 | 分值校验能否拒绝边界外的值？ | 组卷回归断言超限、三位小数和 NaN 被拒绝。覆盖率门槛待定。[组卷回归](backend/core/test_quiz.py) |
| 错误处理 | 论坛扫描报错会跳过自动交卷吗？ | 故障注入断言同轮自动交卷仍调用一次。[调度回归](backend/core/test_scheduled_tasks.py) |
| 安全 | 如何发现密钥泄露、依赖漏洞和越权？ | 运行密钥扫描、依赖审计和权限反例。前端依赖门禁要求高危及以上发现为零。[检查脚本](scripts/check.py) |
| 性能 | 同一负载下索引是否实际生效？ | 对照查询计划和 k6 20 VU × 60 秒的 P95、吞吐与错误率。[压测报告](reports/bench.md) |

## 3. 审核记录

| 发现与验证手段 | 核查对象 | 判据与实测结果 |
| --- | --- | --- |
| AI 自审、故障注入回归 | 定时任务隔离 | 论坛扫描报错后，自动交卷仍应调用一次。旧实现调用 0 次，修复后 1 次。[审核记录](reports/review-scheduled-task-isolation.md) |
| AI 自审、HTTP 复测 | 无默认分值题的随机组卷 | 题可按知识点抽取，规则分值冻结在答卷。样题得 7.50 分，题库分值仍为空。[审核记录](reports/review-random-bank-quiz.md) |
| 预演脚本发现、HTTP 与回归复测 | 登录操作者与异步作业审计 | 登录应能识别操作者，作业受理和处理完成应共享请求 ID，并记录耗时。修复后 40 个 HTTP 检查符合预期。[审核记录](reports/review-demo-audit-20261206.md) |
| AI 自审、PostgreSQL 并发回归与 HTTP 复测 | MCP 一次性确认 | 撤销共享后应拒绝创建待确认请求，两线程同时确认只允许一次 RPC。首轮发现撤销共享后旧工具注册表仍可创建请求，前置定义检查后回归通过，并发仅一次 RPC，其他用户读取 404、确认重放 409。[审核记录](reports/review-mcp-confirmation.md) · [回归](backend/core/test_tool_confirmation.py) |

## 4. 高风险三查

- **并发检查**用 PostgreSQL 独立连接并发开考、交卷和领取索引任务，断言重复开考共用一份答卷、并行交卷仅写一个评分版本、任务只被领取一次。两项回归通过。[记录与复跑命令](reports/risk-concurrency.md)
- **事务检查**在资料入队与索引重建时模拟写入失败，断言前者回滚记录和文件，后者保留上一版片段。两项回归通过。[记录与复跑命令](reports/risk-transaction.md)
- **权限检查**用 JWT 接口和撤权回归核对成员边界。查索引任务时任课教师 200、同班学生 403、外班 404，撤权后工具执行被拒。两项回归通过。[记录与复跑命令](reports/risk-authz.md)

## 5. 门禁与演示

- **本机门禁**的 `make check` 与 `make check-security` 均退出 0，Windows 可分别使用 `python scripts/check.py` 和 `python scripts/check.py --security`。宿主脚本 21 项、后端 281 项、前端 165 项通过，迁移无漂移，生产构建成功。npm 审计仍有 2 项低危、3 项中危。本机冒烟另有 39 个 HTTP 请求符合预期，模型用 mock，MCP 与沙箱走实际服务。当前主干无生效的必过规则，GitHub Actions 因账号账单锁定未执行检查。[本机检查记录](reports/review-repository-cleanup.md) · [主干 CI](https://github.com/Tiamstar/CampusClaw-Team/actions/runs/47741849792)
- **先红后绿**用同一组回归模拟论坛扫描抛异常。测试挂载 `6883d5d` 的调度实现时有 1 项失败、退出 1，替换为修复版后 2 项通过、退出 0。[复跑命令](docs/demo-rehearsal.md#3-复跑高风险三查与门禁)
- **录屏待交**。三分钟内先介绍项目，展示实际运行的功能与安全门禁、红绿测试及退出码，再用手机演示登录 200、提交 202 并返回任务 ID、轮询成功、同一讲义同班 200／跨班 404，最后按请求 ID 回查审计。HTTP 预演采到 `pending` 和 `succeeded`，`running` 由回归覆盖。正式手机演练、队友独立复跑签字及用户反馈待记录。[预演证据](reports/demo-rehearsal-20261206.md) · [演示复跑清单](docs/demo-rehearsal.md)

## 6. 复盘

一次有完整前后证据的返工是 PostgreSQL 词法检索。团队用同一台机器、10,016 条合成知识片段、20 VU × 60 秒复测，三轮检索 HTTP 错误率均为 0%。

| 轮次 | 检索 P95 | 排查与处理 |
| --- | ---: | --- |
| 基线 | 525.29 ms | 查询使用原 `entry_id` 索引，逐行计算文本相似度，核心 SQL 耗时 268.45 ms。 |
| 首次建索引 | 542.60 ms | 新增面向就绪片段的 GIN 索引后，查询计划仍选原索引。沿关联表排查发现统计信息过旧。 |
| 刷新统计后 | 51.15 ms | 对资料、知识条目和知识片段三张表执行 `ANALYZE` 后，查询命中新索引，核心 SQL 降至 0.674 ms。 |

返工增加了一轮查询计划排查和同负载复测。团队保留首次无收益的结果，并将三表 `ANALYZE` 写入迁移。返工人时未统计，团队性能阈值待定。[三轮数据与查询计划](reports/bench.md) · [修复迁移](backend/core/migrations/0020_ready_chunk_trigram.py)
