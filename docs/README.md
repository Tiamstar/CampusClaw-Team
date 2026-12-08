# 文档索引

写给找不到该读哪份文档的人：按你的身份找入口。一个事实只在一份文档里定义，其他文档用链接引用；要找证据（评审、三查、压测记录）去 [reports/README.md](../reports/README.md)。

## 新人上手

| 文档 | 内容 |
| --- | --- |
| [README.md](../README.md) | 一条命令启动、账号创建、检查命令、目录结构 |
| [user-guide.md](user-guide.md) | 按教师、学生角色和任务的使用说明 |
| [glossary.md](glossary.md) | 术语与编号（E1 至 E7、Requirement ID 前缀等） |
| [AGENTS.md](../AGENTS.md) | 工程规则：流程、门禁、七类核查表（含 [后端](../backend/AGENTS.md)、[前端](../frontend/AGENTS.md) 模块规则） |

## 开发者

| 文档 | 内容 |
| --- | --- |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | 变更流程、分支与 PR、OpenSpec 约定 |
| [architecture.md](architecture.md) | 服务拓扑、权限矩阵、状态机、评分公式、并发与幂等模式 |
| [api.md](api.md) | 路由总表 |
| [security.md](security.md) | 威胁与控制：班级隔离、鉴权、限流、审计、密钥、注入防护 |
| [configuration.md](configuration.md) | 环境变量与模型配置 |
| [openspec/](../openspec/) | 规约与变更（行为的真相源） |
| [requirements-traceability.md](requirements-traceability.md) | 需求、规约、验收场景的对应与状态 |
| [features/](features/) | 各能力设计与限制 |
| [research/](research/) | 教学技能选型、题库调研 |
| [templates/](templates/) | 验收记录、贡献记录、用户反馈模板 |

功能文档：

| 能力 | 文档 |
| --- | --- |
| 课程助手与技能 | [assistant-and-skills.md](features/assistant-and-skills.md) |
| 讲义与异步索引 | [materials.md](features/materials.md) |
| MCP 工具 | [mcp.md](features/mcp.md) |
| 观测、告警与审计 | [observability.md](features/observability.md) |
| 作业与 AI 批改 | [coursework.md](features/coursework.md) |
| 测验与题库 | [quiz-and-question-bank.md](features/quiz-and-question-bank.md) |
| 论坛 | [forum.md](features/forum.md) |
| 成绩册与学情 | [grades-and-learning.md](features/grades-and-learning.md) |
| 知识图谱与复习 | [knowledge-graph-and-review.md](features/knowledge-graph-and-review.md) |

## 验收与演示

| 文档 | 内容 |
| --- | --- |
| [acceptance.md](acceptance.md) | 验收场景、夹具、交叉验收流程与记录方式、现状 |
| [demo.md](demo.md) | 演示复跑清单（含从公网地址执行）与 3 分钟录屏脚本 |
| [report.md](../report.md) | 课程项目报告 |
| [reports/README.md](../reports/README.md) | 评审记录、高风险三查、门禁红绿、压测等证据索引；[公网访问](../reports/public-deployment.md)、[使用者反馈](../reports/feedback.md) |

## 运维

| 文档 | 内容 |
| --- | --- |
| [deployment.md](deployment.md) | 本地 Compose、Cloudflare 公网隧道、备选的生产 HTTPS 覆盖、备份与恢复演练 |
| [configuration.md](configuration.md) | 环境变量、模型与告警参数 |
| [security.md](security.md) | 密钥、访问控制与公网隧道的安全事实 |

## 团队与历史

| 文档 | 内容 |
| --- | --- |
| [team.md](team.md) | 分工、协作约定、里程碑 |
| [decisions.md](decisions.md) | 关键决定（范围裁剪、公网访问方式、基线来源），含日期与原因 |
| [history/charter.md](history/charter.md) | 项目章程（历史文档） |
| [history/baseline-v0.1.0.md](history/baseline-v0.1.0.md) | v0.1.0 基座的来源与修复记录（历史文档） |
