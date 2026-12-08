# 术语与编号

写给第一次读本仓库文档、规约和报告的人：解释 E1–E7、需求编号前缀、验收编号和几个反复出现的术语。其他文档第一次出现这些编号时只带一句含义，完整定义以本页为准。

## 功能线 E1–E7

E1–E7 来自小组最初的选题设计，用来划分功能线。P0 为必做，P1 为扩展。

| 编号 | 含义 | 优先级 | 状态与文档 |
| --- | --- | --- | --- |
| E1 | 测验与题库 | P0 | 已实现，[quiz-and-question-bank](features/quiz-and-question-bank.md) |
| E2 | 课堂互动（签到、投票抢答、匿名提问） | P1 | 未实现，规约已移除 |
| E3 | 论坛 | P0 | 已实现，[forum](features/forum.md) |
| E4 | 成绩册与学情 | P0 | 已实现，[grades-and-learning](features/grades-and-learning.md) |
| E5 | 知识图谱与复习 | P0 | 已实现，[knowledge-graph-and-review](features/knowledge-graph-and-review.md) |
| E6 | 完整预览与笔记 | P1 | 未实现（文件预览已有，目录、阅读进度、笔记没有），规约已移除 |
| E7 | 统一通知与日程 | P1 | 仅有成绩发布通知（站内），公告、邮件、iCal 未实现，规约已移除 |

## 需求编号前缀

编号形如 `QZ-004`，在 `openspec/specs/<能力>/spec.md`（进行中的变更在 `openspec/changes/<变更>/specs/<能力>/spec.md`）里以 `### Requirement: QZ-004 ...` 定义；每个变更的 `tasks.md`（已归档的在 `openspec/changes/archive/` 下）把编号映射到验证命令。总表见 [requirements-traceability.md](requirements-traceability.md)。

| 前缀 | 含义 | 所在变更 |
| --- | --- | --- |
| FND | 课程底座：身份与成员授权、讲义检索、助手配置、作业批改与错题、作业异步受理 | `establish-course-foundation` |
| AI | AI 平台：模型调用、RAG 来源、可取消任务、技能、MCP、用量监控 | 同上 |
| SEC | 安全：全链路隔离、文件与富文本安全、关键操作审计、SQL/XSS/CSRF 固定反例 | 同上 |
| DLV | 交付：HTTPS 与公网、性能与恢复证据、CI 门禁与分支保护、容器交付 | 同上 |
| QZ | 测验与题库（E1） | `add-core-teaching-loop` |
| FRM | 论坛（E3） | 同上 |
| GRD | 成绩册与学情（E4）；GRD-004 为诊断报告，GRD-005 为只读 MCP 数据工具 | 同上 |
| KNO | 知识图谱与复习（E5） | 同上 |
| HW | 作业提交、批改与文件预览 | `homework-review` |
| EB | 试卷图文识别与教师题库（exam bank） | `exam-bank-agent` |
| SM | 安全加固与公式展示：SM-001–003 限流、只读配置与成员隐私、MCP 响应上限；SM-004 数学公式安全渲染 | `security-math` |
| BASE | 个人基线导入：来源与可重复运行、请求与工具授权边界、检查与冒烟 | `import-personal-baseline` |
| EDU | 教学技能目录：来源可追溯、应用推荐与绑定兼容、脚本工具验证 | `teaching-skill-catalog` |
| UX | 界面与交互体验（导航、加载占位、错误恢复、批改工作台等 28 条） | `ux-foundation` |

## 验收与过程编号

| 编号 | 含义 |
| --- | --- |
| AC-xNN | 验收用例，字母表示类别：F 底座、A AI 平台、S 安全、D 交付、Q 测验、G 成绩、K 知识图谱、X 跨功能联调；例如 AC-Q03 对应 QZ-003 自动保存。方案见 [acceptance.md](acceptance.md) |
| X01 / X02 | 两条跨功能联调场景，对应 AC-X01（建题、并发交卷、评分、成绩册、学情、复习计划）和 AC-X02（提问、相似帖、带来源草稿、教师发布、待办关闭）；命令 `verify_x01`、`verify_x02` |
| Q1–Q7 | 项目章程里的七个待确认事项（底座来源、身份与任务协议复用、判分口径、资料授权、外部服务、性能与恢复目标、里程碑），见 [history/charter.md](history/charter.md) |
| M0–M6 | 早期规划的里程碑编号，见 [team.md](team.md) |
| T_A / S_A1 | 验收夹具中的账号代号：课程 A 的教师、课程 A 的第一位学生，见 [acceptance.md](acceptance.md) |
| review-NN | `reports/review-01.md` 等审核记录的序号 |

## 术语

| 术语 | 含义 |
| --- | --- |
| 课程 / 班级 | 数据库里的 `Course` 同时承担业务上下文和隔离边界；本仓库文档中"班级隔离"即"按课程隔离"。`Membership(course, user, role)` 记录用户在某课程中是教师还是学生，同一人可在不同课程有不同角色 |
| 七类核查 | AI 生成代码合入前按七个类别逐类核查：接口入口、业务逻辑、数据库、公共函数、错误处理、安全与隐私、性能。每类有核查问题和手段（AI 自审、脚本、人工确认），定义在 [AGENTS.md](../AGENTS.md) |
| 三技能 | 课程要求的三项业务技能：解题引导（`problem-guidance@1.0.0`）、作业批改（`homework-grading@1.0.0`）、错题讲解（`wrong-answer-explanation@1.0.0`）。它们是服务端后台任务，可按课程启停，见 [features/coursework.md](features/coursework.md)；与技能目录里的 18 项教学技能是两套体系，见 [features/assistant-and-skills.md](features/assistant-and-skills.md) |
| 草稿 → 确认 | AI 的产出先作为草稿保存，由教师或用户确认后才生效：批改草稿须逐项复核后才写成绩；论坛答疑草稿须教师发布；知识点候选须教师批准；题库识别结果须确认入库；MCP 工具调用须用户一次性确认 |
| 受理（202） | 接口收到请求、写入任务后立即返回 202 与任务标识，由 worker 异步处理；受理接口的耗时不随处理耗时增长 |
| 幂等键 | 带唯一约束的请求键，重复提交只产生一份结果，例如作业的 `submission_key`、索引任务的请求键 |
| 租约（lease） | worker 认领任务时写入的到期时间；worker 崩溃后租约过期，任务被重新认领 |
| `revision` | 配置或任务上的版本号，更新时必须带上当前值，不符返回 409，用于防止并发覆盖 |
| 夹具（fixture）/ 合成数据 | 为验收人为构造的账号、课程和提交，不是真实师生数据；文档里的证据标注是否合成 |
| mock / 真实模型 | `MODEL_PROVIDER=mock` 返回固定文字、不发网络请求，讲义嵌入用确定性哈希向量（非语义，见 [features/materials.md](features/materials.md#嵌入mock-与真实提供方)）；真实模型验证用显式 `--real` 命令，两类结果分开记录 |
| MCP | Model Context Protocol。平台既是服务端（只读课程数据），也是客户端（调用外部工具），见 [features/mcp.md](features/mcp.md) |
| RAG / RRF | RAG 为检索增强生成；RRF 为倒数排名融合，用来合并关键词与向量两路检索结果，见 [features/materials.md](features/materials.md) |
| SSE | Server-Sent Events，助手流式回复所用的单向流 |
| P95 | 第 95 百分位耗时，从原始样本计算，不对分桶取平均 |
| SLO / RPO / RTO | 服务水平目标 / 恢复点目标（最多丢失多久的数据）/ 恢复时间目标。本项目均未冻结，见 [deployment.md](deployment.md) |
| Cloudflare 隧道 | `cloudflared` 把本机 `localhost:5174` 映射到 `https://<随机名>.trycloudflare.com` 的公网访问方式，`make tunnel` 启动，见 [deployment.md](deployment.md#公网访问cloudflare-隧道) |
| 门禁 | 把检查挂到 CI 并保护 main 分支，不满足不能合入；`make check` 与 `make check-security` 是门禁命令 |
| 先红后绿 | 先在改动前的代码上跑出失败（红），再修复并跑通（绿），记录于 [reports/gate-red-green.md](../reports/gate-red-green.md) |
| Harness | 约束 AI 编码的仓库规则体系：根 `AGENTS.md`、`backend/AGENTS.md`、`frontend/AGENTS.md`、OpenSpec 规约和门禁脚本 |
| OpenSpec / change | 规约驱动开发的工具与目录；一个 change 是 `openspec/changes/<名称>/` 下的 proposal、design、tasks、specs 四件套；归档后移到 `openspec/changes/archive/<日期>-<名称>/`，规约并入 `openspec/specs/` |
