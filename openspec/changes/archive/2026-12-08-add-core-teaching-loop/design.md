# P0 教学闭环设计

## Context

底座的授权链、审计和任务模式见 [establish-course-foundation 的 design](../2026-12-08-establish-course-foundation/design.md)。本 change 在 `backend/core/` 内新增四组模块，各自有模型、服务与视图文件：

| 能力 | 模型 | 服务 | 视图 |
| --- | --- | --- | --- |
| quiz | `quiz_models.py` | `quiz_service.py`、`quiz_ai.py`、`question_import.py` | `quiz_views.py` |
| forum | `models.py` 中的 `ForumPost` 等 | `forum_service.py` | `forum_views.py` |
| gradebook | `gradebook_models.py`、`diagnostic_models.py` | `gradebook_service.py`、`learning_service.py`、`diagnostic_service.py` | `gradebook_views.py`、`learning_views.py`、`diagnostic_views.py`、`data_mcp.py` |
| knowledge | `graph_models.py`、`review_models.py` | `graph_service.py`、`review_service.py` | `graph_views.py`、`review_views.py` |

跨模块协作通过服务层函数：`knowledge` 提供稳定知识点 ID，`quiz` 提供评分版本，`gradebook` 的 `learning_service` 计算掌握度，图谱与复习路径复用同一函数，不各自重算。

## Goals / Non-Goals

目标：把 E1、E3、E4、E5 的行为写成可逐条判定的规约，并让测验、成绩、掌握度、复习路径四处使用同一口径。非目标见 [proposal 的 Non-goals](proposal.md#non-goals)。

## Decisions

### D1 班级隔离在服务端数据访问层实现，列表与按 ID 访问都校验

每个视图先用 `access(user, course_id, teacher=False)`（论坛、成绩册、图谱、测验各有同名薄封装，内部调用 `views.member`）确认成员与角色，再按课程过滤查询。按 ID 访问时先取对象，用对象自身的课程 ID 调用 `access`，再比对所有权（例如 `accessible_attempt` 对非教师比较 `attempt.student_id`）。请求体里的 `course_id`、`student_id` 只作为过滤条件，且必须通过同一校验：学情接口对非本人的 `student_id` 返回 403（同课程成员但非本人）。非课程成员一律 404 且响应与不存在的资源相同，规则见 `establish-course-foundation` 的 SEC-005。

备选方案：

- 在序列化层隐藏字段：放弃，响应存在即可能泄露，且无法阻止写入。
- 单独的"权限服务"统一判定：放弃，现有 `member` 已覆盖课程与角色，再抽象一层只增加跳转而不增加规则。

### D2 测验一致性：快照、版本号、行锁

- 开考：`atomic{ 锁测验行 → 锁课程行 → 抽题 → 生成快照与 snapshot_hash }`。同一学生重复开考返回已有答卷（`unique(quiz, student, number)`）。快照不含答案键给学生。
- 保存：`QuizSaveReceipt` 以 `unique(attempt, key)` 做幂等；答案版本（`answer_revision`）不匹配、同键内容不同或截止后返回 409。
- 交卷：锁定测验与答卷行，只有第一次合法状态转换生效；`QuizGradeRevision` 以 `unique(attempt, revision)` 保证一个评分版本只写一次。
- 截止：有效截止为"测验关闭时间"与"个人限时"较早者，仅用服务端时间；到点交卷由 `forum-worker` 每 60 秒执行 `expire_attempts`，worker 延迟不延长答题窗口，因为保存接口自己检查截止。

备选方案：用 Celery 延时任务在精确时刻交卷，放弃，原因是任务丢失时没有补偿；现方案按"截止时间已过且未交卷"扫描，天然可重放。乐观版本号之外再加分布式锁，放弃，行锁足够。

### D3 评分与成绩：确定性规则 + 复核版本

客观题评分使用冻结规则（多选完全匹配、填空去空白后匹配）；简答题只产生 `QuizSuggestion`（单独存储）并等待教师复核；教师复核生成新的 `QuizGradeRevision`。成绩册 `GradeSnapshot` 以 `unique(course, fingerprint)` 去重，指纹由策略版本与各来源记录及评分版本算出，所以同一数据重复生成得到同一份快照；来源变化后已发布快照被标记为过期（`stale`）。测验多次作答固定取总分最高的一次（并列取较新），作业取最新提交版本，这是写死的规则，不是教师可配置项。

备选方案：事件回放同步成绩，放弃，当前规模下直接从来源表计算快照更简单，且指纹能检测变化。总评用浮点数，放弃，全程 `Decimal` 并以 ROUND_HALF_UP 保留两位。

### D4 AI 输出只落草稿

论坛草稿 `ForumDraft`、知识点候选 `GraphCandidate`、诊断报告 `DiagnosticVersion`、复习路径 `ReviewPlan` 都有显式的审核状态；发布动作必须由教师（路径由学生本人）带确认标志触发。AI 的引用必须来自本次检索或输入给定的片段，服务端校验引用属于输入集合（`invalid_source`、`citation_labels` 失败码）。模型不可用不阻断保存答案、交卷、人工评分或人工答疑。

### D5 知识图谱用关系表并在批准时检查成环

先修关系存于 `GraphEdge`（`unique(course, prerequisite, target)`），批准候选时在事务内合并到现有图后调用 `assert_acyclic`，任一失败整体回滚，不留半个节点。无证据的节点掌握度为 null，在路径里标为"暂无有效评分证据"，不当作薄弱。路径顺序由确定性先修排序给出，薄弱目标会连带其掌握良好的先修节点；模型只输出每步解释，输出里多出的引用或改动顺序会使生成失败。备选 Neo4j 等图数据库，放弃：节点与边在课程规模下是小数据，PostgreSQL 已有，且需要与成绩数据同事务一致。

### D6 异步任务与幂等键

| 任务 | 触发 | 幂等 | 执行者 |
| --- | --- | --- | --- |
| 论坛草稿 | 教师请求（同步生成，失败落草稿状态） | 草稿发布以草稿 ID 幂等，首次 201 重复 200 | Web 进程 |
| 到点交卷 | 扫描 | 状态转换只生效一次 | `forum-worker` |
| 论坛未答复提醒 | 扫描 | `unique(post, teacher, reason)` | `forum-worker` |
| 复习任务、诊断报告 | 请求入队 + 扫描 | 任务状态机与依据指纹，取消后迟到结果丢弃 | `forum-worker` |
| 复习提醒 | 学生确认 | `unique(plan, schedule_revision, point_id, offset_days)` | 事务内批量创建 |
| 题库批量导入 | 教师提交 | `unique(course, actor, key)`；同键不同文件 409 | Web 进程，单事务 |

题库导入事务边界：解析与全批校验在事务外完成；通过后在单个 `atomic` 内写入全部题目与回执，任一失败不留部分题目。

### D7 MCP 数据工具只读且不信任模型传入的身份

`/api/mcp/course-data/` 是无状态 JSON-RPC 端点，用当前 Bearer 登录身份执行，参数用 JSON Schema 校验并禁止额外字段（`student_id`、`sql`、`url` 等），每次调用写 `mcp.<工具名>` 审计。备选"让模型直接查库"，放弃，无法限定字段与课程。

## Risks / Trade-offs

| 风险 | 缓解 |
| --- | --- |
| 成绩、掌握度、图谱着色三处口径不一致 | 三处复用 `learning_service`，KNO-003 要求逐字段一致并有测试 |
| 到点交卷依赖 `forum-worker` 每 60 秒扫描，最长延迟约 60 秒 | 保存接口自检截止，延迟只影响"自动交卷"的时间点，不影响可写入窗口 |
| 区分度在样本少于 8 时无意义 | 返回 null 并在响应里给出样本量 |
| 修改题库影响已开考试卷 | 快照冻结，QZ-002 有场景 |
| 论坛草稿在 Web 进程内调用模型，请求耗时受模型影响 | 已有超时分类与失败状态；改为异步化列入 Open Questions |
| 诊断与复习任务共用 `forum-worker`，一项卡住会延迟其余 | 每项扫描独立 `try/except`（`test_scheduled_tasks`），但仍是串行执行 |

## Migration Plan

迁移 0010（论坛）、0011（测验）、0012（成绩册）、0013（知识图谱）、0014（复习计划）、0015（诊断报告）、0025（批量导入）。均为新增表与索引，不改动底座表数据。回滚：常规做法是升级前按 [备份与恢复演练](../../../../docs/deployment.md) 备份，在独立库恢复并验证后再升级；出问题时用备份恢复。`migrate core 0009` 会同时回退其后的所有迁移（含 0016–0034），只用于没有学生数据的临时环境。已有学生答卷、成绩时，保留表并在应用层停用入口，不删除数据。

## Open Questions

- 论坛草稿是否改为异步任务（现为请求内生成，受模型耗时影响）。
- 区分度的最小样本数 8 是否需要教师可配置。
- 成绩册是否需要让教师选择"测验取最高/最新/平均"；现为固定取最高。
