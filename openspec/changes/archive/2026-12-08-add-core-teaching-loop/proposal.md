# 实现 P0 教学闭环

## Why

任课教师需要在同一个平台上出题组卷、收答疑问题、看成绩和学情；学生需要知道自己哪些知识点薄弱并得到复习安排。如果这四件事各自独立，AI 功能就会退化成与教学数据脱节的聊天框，教师也无法核对分数从何而来。

初步设计把它们拆成四个 P0 模块：E1 测验与题库、E3 论坛、E4 成绩册与学情、E5 知识图谱与复习。它们通过统一的知识点 ID、正式评分版本和课程成员授权连接。

## What Changes

- E1 `quiz`：五类题题库、随机组卷与不可变试卷快照、带版本的自动保存、幂等交卷、客观题确定性评分与教师复核、题目统计、XLSX/DOCX 批量导入。
- E3 `forum`：课程论坛、匿名、相似帖提示、带引用的 AI 答疑草稿与教师发布、未答复站内提醒。
- E4 `gradebook`：权重成绩册、Excel 导出、知识点学情、可复核的诊断报告（HTML/PDF）、三个只读 MCP 工具。
- E5 `knowledge`：知识点与先修关系的 AI 抽取与教师校对、资源关联、掌握度、受先修顺序约束的复习路径与间隔提醒。
- 新增三项可启停技能（答疑草稿、学情诊断、知识点抽取）。

## Non-goals

- 不做自动作弊定性，不做 AI 最终判分，不做 AI 自动发布论坛回复、成绩或报告。
- 不做手写答案的自动识别评分（手写图片只供教师人工批改）。
- 不做邮件、日历、公告提醒：P0 的提醒是站内待办；课堂签到、投票抢答（E2）、完整资料预览与笔记（E6）、公告与日历订阅（E7）本学期未实现，也没有对应 change。资料引用只要求可回查到资料标识与片段。
- 不处理旧版 XLS/DOC、PDF、扫描件的题库导入。
- 不在本 change 内重复定义试卷图片识别建题（见 [exam-bank-agent](../2026-12-08-exam-bank-agent/proposal.md)）与成绩发布站内通知（见 [ux-foundation](../2026-12-08-ux-foundation/proposal.md)）；这两处与本 change 的 QZ-002、QZ-005、QZ-008、GRD-001 相互引用，不复制条目。
- 判分与学情口径是工程约定：真实学生成绩未经教师确认前，不用于验证产品效果。

## Capabilities

### New Capabilities

- `quiz`：E1 测验、题库、试卷快照、评分与统计（QZ-001 至 QZ-008）。
- `forum`：E3 论坛治理与教师审核的 AI 答疑（FRM-001 至 FRM-004）。
- `gradebook`：E4 成绩、学情、诊断报告与只读数据工具（GRD-001 至 GRD-005）。
- `knowledge`：E5 知识图谱、掌握度与复习计划（KNO-001 至 KNO-004）。

### Modified Capabilities

无。依赖的授权、审计和异步任务模式由 [establish-course-foundation](../2026-12-08-establish-course-foundation/proposal.md) 定义，本 change 不复制也不削弱。

## Impact

- 代码：`backend/core/` 的 `quiz_*`、`question_import.py`、`forum_*`、`gradebook_*`、`learning_*`、`diagnostic_*`、`graph_*`、`review_*`、`data_mcp.py`，前端 `QuizWorkspace.vue`、`ForumWorkspace.vue`、`GradebookWorkspace.vue`、`LearningWorkspace.vue`、`DiagnosticWorkspace.vue`、`GraphWorkspace.vue`、`ReviewWorkspace.vue`。
- 接口：[docs/api.md](../../../../docs/api.md) 中 `quizzes`、`questions`、`quiz-attempts`、`forum`、`grade-*`、`gradebook`、`learning`、`diagnostic-*`、`graph`、`review-*`、`mcp/course-data`。
- 数据：迁移 0010（论坛）、0011（测验）、0012（成绩册）、0013（知识图谱）、0014（复习计划）、0015（诊断报告）、0025（批量导入）；见 design.md 迁移计划。
- 后台：`forum-worker` 的每分钟扫描承担到点交卷、论坛提醒、复习任务、诊断报告和图谱抽取恢复。
- 分工与验收：E1/E4 由李非凡实现，E3/E5 由陈志康实现，互相交叉验收；验收没有当时的书面记录，按组员陈述勾选，见 tasks.md 第 5 节。
- 风险：成绩与掌握度的口径错误会影响多处展示；以同一服务函数计算并在 KNO-003 要求成绩页与图谱一致来控制。
