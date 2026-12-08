# 作业、AI 批改与错题闭环

写给布置作业的教师、提交作业的学生和维护批改队列的开发者：说明作业从提交、异步受理、人工或 AI 辅助批改、公开成绩，到学生错题复习的完整规则，以及每一步的接口、限额和失败处理。

## 规则

- **提交**：学生可提交文字（≤ 50000 字）、多个附件（≤ 10 个，合计 ≤ 50 MB，单文件上限由作业设置的 1–50 MB 决定，扩展名须在作业允许范围内）或两者混合。补交产生新版本，旧版本保留。截止时间（`due_at`）之后，`allow_late=false` 的作业拒绝提交（403“作业已截止”），`allow_late=true` 的作业接受并标记 `is_late`。创建作业时 `due_at` 须晚于当前时间，否则 400。
- **受理是异步的**：首次有效提交返回 202、版本字段和 `task_id`；`coursework-worker` 随后核对学生仍是课程学生、作答非空、附件属于本课程且文件仍在存储里。该任务只核对"提交可用"，不解析文档、不评分。
- **批改**：教师人工评分（0 到满分，最多两位小数），或先发起 AI 草稿再逐项复核后保存。评分写入时可同时选择是否公开；改动已有分数必须填写修改说明（≤ 500 字）。每次保存、公开、撤回都生成一条 `SubmissionGradeRevision`，历史可追溯。
- **AI 草稿不改正式成绩**：AI 只产出逐项建议。原因是模型输出的语义无法由结构校验保证，如果建议能直接落成绩，一次模型误判就会成为学生看到的分数。只有教师在 `grade` 接口里带上 `ai_task_id` 和逐项复核结果，并明确保存，才写入正式分数。
- **学生可见范围**：学生只看到已公开的成绩、评语和当前版本的逐项复核；未公开分数、教师 AI 草稿不进入学生响应。
- **错题闭环**：学生的错题是"最新提交、当前已公开评分、教师逐项复核后仍未满分的评分项"。学生可对这些项发起错题讲解，并记录自己的复习状态。整体人工评分（没有逐项结构）不推测具体错题。
- **撤回与改分的影响**：撤回公开、改分或补交后，旧的讲解不再返回，复习记录绑定评分修订而不套用到新评分；历史任务和评分修订不删除。
- **解题引导**：课程成员（含教师）可就自己的问题发起引导任务，只检索本课程资料并给出渐进提示，不替学生完成作业，不评分。

## 接口

路由全表见 [api.md](../api.md)，以下为本功能的行为约定。非课程成员访问以下任一路由都得到 404，规则见 [api.md](../api.md)；下表的 403 只指角色不够。

### 作业与提交

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/assignments/` | GET | 成员；学生额外得到 `my_versions`。每条作业含 `is_past_due`（已过 `due_at`）、`is_closed`（已过 `due_at` 且 `allow_late=false`，此时提交会被拒绝）、`effective_extensions`（实际允许的扩展名，`allowed_extensions` 为空时为全部支持格式）、`extensions_restricted`（教师是否限制了格式） |
| `courses/{id}/assignments/` | POST | 教师；标题 ≤ 200 字，`due_at` 须带时区且晚于当前时间，`max_file_size_mb` 1–50，`max_score` 0–99999.99。附件格式被拒时，错误文案列出支持的格式 |
| `assignments/{id}/` | GET | 成员；字段同列表 |
| `assignments/{id}/` | DELETE | 任课教师；204。已有学生提交 409“已有学生提交，不能删除该作业”；学生 403；不存在 404。同时删除作业附件记录与文件，写审计 `assignment.delete`。前端没有删除按钮，只有接口 |
| `assignments/{id}/submissions/` | GET | 教师；按学生列出全部版本，含评分历史 |
| `assignments/{id}/submit/` | POST | 学生；`Idempotency-Key` 请求头或 `submission_key`（1–64 位字母、数字、下划线、连字符）可选。首次 202；同键同内容重放 200 返回原回执；同键内容不同 409 |
| `submission-tasks/{task_id}/` | GET | 本人学生或本课程教师；`task_id` 即提交版本 ID；其他人 404 |
| `submission-versions/{id}/review/` | POST | 教师；标记开始批改，只能针对最新版本，否则 409 |
| `submission-versions/{id}/grade/` | POST | 教师；`score`、`feedback`（≤ 10000 字）、`reason`、`published`、`expected_revision`，可选 `ai_task_id` + `reviewed_items`。版本冲突 409 |
| `submission-versions/{id}/publication/` | POST | 教师；`published`（公开或撤回）+ `expected_revision`；状态未变化时原样返回 |
| `grading-queue/` | GET | 教师；跨自己任课的课程。`?kind=assignment`（默认，各提交的最新且未评分版本）或 `quiz`（已交卷待复核答卷）；`?page=` 1–10000，每页 30，返回 `next_page`；按提交时间升序 |

版本状态 `unsubmitted → submitted → pending_review → graded`。文件预览与下载沿用资料的授权与格式表，见 [materials.md](materials.md#支持的格式)。

### AI 批改、错题讲解与引导

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/coursework-settings/` | GET | 成员；返回三个开关与 `revision`，没有记录时返回内存默认值，GET 不写库 |
| `courses/{id}/coursework-settings/` | POST | 教师；`grading_enabled`、`explanation_enabled`（布尔，必填）、`guidance_enabled`（可选）、`expected_revision`；不一致 409 |
| `submission-versions/{id}/ai-tasks/` | GET | 教师看该版本全部任务（最近 30 条）；学生只看自己发起的讲解任务 |
| `submission-versions/{id}/ai-tasks/` | POST | 教师发起 `kind=grading`，须带 `request_key` 和 `rubric`；学生仅限本人版本发起 `kind=explanation`，须带 `item_id`。只入队，202，不调用模型；无权 403，冲突 409 |
| `coursework-tasks/{id}/` | GET | 发起人，或任务所在课程的教师（引导任务只有发起人能看）；`current=false` 表示依据已变化，此时学生拿不到 `result` |
| `coursework-tasks/{id}/` | POST | `{"action":"cancel"\|"retry","expected_revision":n}`；`cancel` 仅限 `queued`/`running`，`retry` 仅限 `failed`/`cancelled`，否则 409；重试返回 202 和新任务，发起人是当前调用者 |
| `courses/{id}/guidance-tasks/` | GET / POST | 课程成员；POST 须带 `question`（1–10000 字）和 `request_key`；GET 返回本人最近 30 条 |
| `courses/{id}/wrong-answers/` | GET | 仅学生（教师 403）；`?page=` 1–10000，每页 20 份提交，`has_more` 指示后续页；含每个未满分项的复习状态 |
| `submission-versions/{id}/wrong-answer-reviews/` | GET | 仅提交本人；返回 `{item_id: {status, note, revision, updated_at}}` |
| `submission-versions/{id}/wrong-answer-reviews/` | POST | 仅提交本人；`item_id`（≤ 120）、`status`（`reviewing`/`mastered`）、`note`（≤ 500 字）、`grade_revision`、`expected_revision`；评分依据已变化或记录版本过期 409 |

评分标准 `rubric` 为 1–20 项，每项有 `title`（1–200 字）、`reference`（≤ 5000 字）、`maximum`（> 0），各项满分之和必须等于作业满分；服务端按顺序生成 `c1…cN` 作为评分项 ID。评分标准只属于这一次批改请求，不是可复用的题库。

`grade` 带 `ai_task_id` 时的校验：任务必须是该版本最新有效的批改草稿，`reviewed_items` 与评分标准逐项对应，分数有限且在 0 到该项满分之间，逐项之和必须等于总分。保存后评分版本加 1，草稿因此失效，不能二次采用。

### 成绩通知与课程总览

| 路由 | 方法 | 行为 |
| --- | --- | --- |
| `notifications/` | GET | 当前用户的成绩通知，`?page=` 每页 20，返回 `unread_count`、`next_page`；只含当前仍是课程成员的课程 |
| `notifications/unread-count/` | GET | 未读数 |
| `notifications/{id}/read/` | POST | 标记已读，重复调用无副作用 |
| `notifications/read-all/` | POST | 全部标记已读，返回 `marked_count` |
| `courses/{id}/overview/` | GET | 课程成员；只读。教师得到待批改作业数、待复核答卷数、临近截止作业；学生得到待提交数、已错过数、进行中答卷。另含已发布且未关闭的测验（≤ 5）、最近 3 条论坛帖子标题与解决状态。列表长度上限 5/5/5/3，不返回答案、分数或匿名作者 |

通知在公开成绩的同一事务内写入：作业在 `save_grade_revision` 里创建，测验在 `grades_publish` 时按 200 条一批 `bulk_create(ignore_conflicts=True)`。事件键 `assignment:{版本}:{评分修订}`、`quiz:{测验}:{测验修订}:{答卷}` 加上 `(recipient, event_key)` 唯一约束，使重复公开不产生重复通知。通知里不保存分数，读取时只有对应评分版本仍是当前公开版本才返回分数，否则 `availability=updated`，所以撤回或改分后不会通过通知泄露旧分数。通知写入失败会让公开操作整体回滚。

## 状态与失败路径

AI 任务状态：`queued → running → draft`（批改，等待教师复核）或 `succeeded`（讲解、引导）或 `failed` / `cancelled`。`phase` 依次为 `queued`、`read_answer`、`read_attachments`（引导任务为 `search_materials`）、`generate_draft`、终态；每次变化 `revision` 加 1 并追加 `events`。

提交受理状态：`pending → running → succeeded | failed`。`running` 超过 3 分钟的任务会被下一轮重新领取。核对失败只标记 `failed`，版本和附件保留，教师仍可人工批改。

### 限额

| 项 | 值 |
| --- | --- |
| 单次模型调用 | ≤ 60 秒，且不超过剩余执行时间 |
| 任务总时限 | 150 秒（Linux 主线程 `SIGALRM`，覆盖附件解析） |
| 运行租约 | 180 秒；过期的 `running` 任务被扫描标为 `failed`，不自动重试 |
| 附件 | 教师题目附件与学生作答附件均可读；仅 TXT/MD/CSV/PDF/DOCX，单个 ≤ 10 MiB，合并文本 ≤ 80000 字 |
| 模型输入 / 输出 | 输入 JSON ≤ 160000 字符，输出 ≤ 50000 字符 |
| 评分建议 / 讲解 | 逐项评语 1–2000 字；讲解与引导正文 ≤ 6000 字 |
| 引导检索 | `keyword` 模式取 5 片段，每片段截 3000 字，课程已索引资料超过 500 份时拒绝 |
| 并发 | 同一发起人 + 版本 + 技能只有一个活动任务；引导任务同一用户同一课程只有一个 |
| worker | 每 2 秒扫描，每轮最多认领 3 个任务；同时处理最多 20 个待核对提交；容器内存 1 GiB，上传卷只读 |

### 失败与迟到结果

- **附件不可解析**：图片、无文本、损坏、加密或超限的附件使任务明确失败并提示人工批改，不会忽略附件只按文字评分。系统没有 OCR，也没有视觉判卷。
- **依据变化**：领取时、读取每个附件前、调用模型前和结果生效前，都重算依据指纹并核对发起人和学生仍是有效成员、开关与配置版本未变、提交仍是最新、评分修订未变。任何一项变化，任务标记 `failed`，迟到的建议不会写入。
- **取消**：取消后状态与租约令牌拦截迟到结果。已发给模型服务的请求无法撤回，产生的费用不回滚。
- **错误脱敏**：对用户只返回三类受控文案（附件问题、超时、通用失败），不含模型服务地址、令牌或原始异常；来源快照保存在数据库，不写日志。
- **输出校验**：批改输出必须是 `{"items":[{id, score, feedback}]}`，数量和 ID 与评分标准完全一致；分数有限、在范围内、最多两位小数。引导输出里的引用 `[m资料ID:c片段ID]` 必须属于本次检索结果，否则整份输出作废；无命中时正文以固定前缀说明"课程资料未命中"。

### 锁顺序与幂等

- 锁顺序固定为 `Course → Submission → SubmissionVersion / CourseworkTask`，入队、执行、复核保存、公开和错题自评都遵守，避免评分与任务相互死锁。HTTP 校验、读取与提交分开；模型调用和附件解析都在事务外。
- `request_key`（1–100 位字母、数字、下划线、连字符）在 `(课程, 发起人)` 内唯一。同键同内容返回原任务；同键内容变化 409。内容由依据指纹（作答、附件、评分标准、评分修订）决定。
- 提交同键重放按内容哈希判断，哈希包含文字、文件名、大小和文件字节。

## 数据

| 表（模型） | 说明 |
| --- | --- |
| `SubmissionVersion` | 提交版本；`processing_status`/`processing_started_at`/`processing_finished_at`（迁移 0033）、`processing_request_id`（0034，使后台完成事件能用受理请求的请求号回查审计） |
| `SubmissionGradeRevision` | 评分修订，含 `reviewed_items` 与 `ai_task`（0018）；公开、撤回保留相同逐项记录 |
| `CourseworkSettings` | 每课程一条，三个开关与 `revision`（0018；`guidance_enabled` 在 0019） |
| `CourseworkTask` | AI 任务；唯一约束 `unique_coursework_request`、`unique_active_coursework`、`unique_active_guidance`（0018） |
| `WrongAnswerReview` | 错题自评，`(version, student, grade_revision, item_id)` 唯一，只存状态和备注，不进入审计和模型（0031） |
| `GradeNotification` | 成绩通知，`(recipient, event_key)` 唯一，作业与答卷二选一的 CHECK 约束（0032） |

技能标识：`homework-grading@1.0.0`、`wrong-answer-explanation@1.0.0`、`problem-guidance@1.0.0`。审计动作 `coursework.enqueue`、`coursework.execute` 和各终态，字段含技能标识、请求号、耗时；用量与告警见 [observability.md](observability.md)。

## 配置

模型协议、密钥和名称见 [configuration.md](../configuration.md)；本功能没有独立的环境变量。技能开关是课程级数据（`coursework-settings`），不是配置文件。`coursework-worker` 的容器定义见 [deployment.md](../deployment.md)；它同时运行提交受理扫描和 AI 任务扫描。

## 已发现的缺陷与修复

| 现象 | 原因 | 修复 | 回归位置 |
| --- | --- | --- | --- |
| 批改任务失败，模型返回了带技能名外壳的 JSON | 两个技能共用同一份输出约定，模型混用字段 | 每个技能单独的输出约定，批改根字段只有 `items`，不输出 `explanation` | `core.test_coursework` 的 `test_real_text_attachment_is_passed_with_source_kind_and_no_paths` 断言提示词只含批改约定 |
| 讲解把题目里未展示的算式说成学生写出的内容 | 提示词没有区分"学生实际写的"和"给出的正确解法" | 提示词要求区分两者，没有具体代入过程时只能说"未展示具体计算，无法确定出错环节" | 模型语义行为，无自动用例；规则在 `coursework_service.py` 的 `OUTPUTS['explanation']` |
| 错题讲解任务因 LaTeX 反斜杠不符合 JSON 字符串规范而失败 | 讲解也要求模型输出 JSON，公式里的 `\` 未转义 | 讲解改为输出 Markdown 正文，评分仍用严格 JSON | `test_wrong_explanation_only_current_published_own_review_and_revocation` 用 Markdown 正文走完整流程 |
| 后台完成事件的请求号与受理请求不同、耗时为 0，演示无法按请求号回查 | 受理时没有保存请求号 | 增加 `processing_request_id`（迁移 0034）并在完成事件使用 | `core.test_homework` 对请求号与耗时的断言；见 [reports/README.md](../../reports/README.md) 中审核记录 03 |

## 已知限制

- 删除作业只有接口，前端没有按钮；学生提交与教师删除同时发生时，极端情况下可能触发外键错误（500），没有专门处理。
- 没有 OCR、视觉判卷和编程沙箱判题；含图片的作答只能人工批改。
- 错题只覆盖"教师逐项复核过的作业评分项"，测验错题不进入该入口。
- 错题列表每页 20 份提交，每份提交还有一次逐项自评查询，没有批量优化。
- `SIGALRM` 总时限只在 Linux 容器主线程生效，原生 Windows 不能运行 worker。
- 幂等和快照保证的前提是文件只通过应用写入；直接改存储或数据库不在保证范围。
- 通知只在站内显示，没有邮件、日历或实时推送，也不补发功能上线前的历史成绩。
- 没有对大班级并发提交、批量公开做压测。

## 如何验证

```bash
# 后端：作业、AI 批改、错题、通知、课程总览（先 make prepare）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_coursework core.test_homework core.test_notifications core.test_dashboard --noinput

# 前端
cd frontend && npx vitest run tests/coursework.test.ts tests/homework.test.ts tests/wrongAnswers.test.ts tests/notifications.test.ts tests/courseOverview.test.ts tests/gradingCenter.test.ts

# worker 健康检查（Compose 已启动）
docker compose exec coursework-worker python manage.py process_coursework_tasks --health
```

证据索引见 [reports/README.md](../../reports/README.md)。与本功能直接相关的审核记录：[review-04.md](../../reports/review-04.md)（学生作业异步受理，含 202、任务状态和迁移 0033）、[review-03.md](../../reports/review-03.md)（请求号回查，迁移 0034）、[review-wrong-answer-state.md](../../reports/review-wrong-answer-state.md)（错题自评）、[review-grade-notifications.md](../../reports/review-grade-notifications.md)（成绩通知）、[review-course-overview.md](../../reports/review-course-overview.md)（课程总览）。
