# 测验与题库

写给出题组卷的教师、答题的学生和维护测验服务的开发者：说明题库怎么建（手工、模板导入、上传原卷由模型识别）、测验怎么组卷发布、学生怎么作答交卷、成绩怎么复核公开，以及 AI 评阅建议和统计的口径。

## 规则

### 题库

- 五种题型：`single` 单选、`multiple` 多选、`boolean` 判断、`blank` 填空、`short` 简答。选择题的选项最多 10 个，答案用从 0 开始的下标；判断题答案为 `true`/`false`。
- 题库里的题**不要求分值，答案和解析可以为空**。分值在组卷时设置；没有答案键的客观题不会自动记零，而是进入人工批改。这样做是因为识别出的草稿常常没有答案，强制要求答案只会让教师先编造一个答案才能入库。
- 题库按教师隔离：题目、题组、原卷来源都有 `owner`，同课程的其他教师看不到也不能组卷。迁移前创建、没有所有者的旧题只由课程创建者管理。
- **题组**由一段共享材料（≤ 30000 字，可含图）和有序子题组成，一层嵌套。固定选题时必须按原顺序选取整组，不能拆散或打乱子题，因为材料和子题拆开后学生看到的就是残缺的题。随机抽题只抽独立题（不属于任何题组）。
- 题干、选项、解析里的图片只能通过 `{{asset:ID}}` 引用本人上传的配图；`![](…)` 和 `<img>` 等外部图片链接被拒绝。公式使用与助手对话相同的净化 Markdown/KaTeX。

### 组卷与发布

- 固定选题：≤ 100 题，且每道题在 `question_scores` 里有分值（0.01–99999.99，最多两位小数）。
- 随机组卷：≤ 20 条规则，每条 `{kind, count(1–50), point_id?, score?}`，总题数 ≤ 100。规则带 `score` 时可抽没有题库分值的题，并把规则分值写入答卷快照；不带 `score` 的旧规则只抽已设分值的题。固定选题和随机规则二选一。
- 限时 1–240 分钟（默认 30），次数 1–10（默认 1）。时间须带时区，`opens_at < closes_at ≤ answers_at`。
- **截止时间公式**：个人截止 = `min(closes_at, 开考时刻 + 限时)`。
- 状态：`draft → published → closed`。已发布的测验不能改配置；要调整就新建测验，因为旧答卷依赖冻结的试卷，改配置会让历史成绩失去依据。
- 开考时冻结整份试卷（题干、选项、答案、分值、材料、配图引用、知识点）。之后修改或停用题库不影响已开始的答卷；整卷的 `snapshot_hash` 由按题号排序后的快照决定，随机顺序不影响分组。

### 作答与交卷

- 开考重复调用返回同一份进行中的答卷；上一份已到期则先自动交卷再判断次数。
- 保存答案需要 `expected_revision` 和幂等键（`Idempotency-Key` 请求头或 `key`，1–64 位字母、数字、下划线、连字符）：同键同内容重放原回执，同键内容变化 409，版本落后 409，截止、已交卷或测验已关闭后禁止写入（409）。
- 手工交卷与到期自动交卷共用同一个状态转换，使用**最后一次成功保存**的答案；未保存的内容不进入交卷。
- 到期交卷由定时任务完成（见 [forum.md](forum.md#定时任务)里的 `forum-worker`，它同时负责到期交卷），读取接口（GET）不会触发交卷。服务端截止始终拒绝到期后的写入，所以扫描延迟不会让学生多答。
- 简答题可上传手写图片：PNG/JPEG/WebP，≤ 5 MiB，≤ 2000 万像素，每题最多上传 10 次，一份作答最多引用 3 张。

### 评分口径

| 题型 | 规则 |
| --- | --- |
| 单选、判断 | 作答等于唯一正确答案 |
| 多选 | 选项集合与答案集合完全相同才得分，不给部分分 |
| 填空 | 去掉首尾空白后，与任一等价答案完全相同（区分大小写） |
| 简答、无答案键的题 | 待复核，不自动给分 |

客观题由服务端确定性计分；全部题目都有分数时答卷为 `finalized`，否则 `awaiting_review`。教师复核必须带理由（≤ 500 字）和 `expected_revision`（评分版本），每次复核生成一条 `QuizGradeRevision`，并**自动撤回该测验的成绩公开**，因为已公开的总分和新分数不再一致。

### 可见性

- 学生只看到自己的答卷。分数在测验 `grades_published` 且答卷 `finalized` 后可见。
- 答案、解析和解析配图在 `answers_at` 之后、且答卷已交卷时才开放；公开成绩时不会提前泄露答案键。
- 成绩发布（`grades_publish`）遇到进行中或待复核答卷返回 409。

### 统计

每个学生取最高的已定稿总分，并列取最新交卷；只比较冻结试卷相同（`snapshot_hash` 相同）的答卷。正确率为满分人数占比，平均得分率为各题得分/满分的均值；区分度为总分前 27% 与后 27% 的该题得分率之差，使用十进制计算。样本不足 8 人、分组不足 2 人、总分全部相同时，区分度返回 `null`。`pending_attempts` 给出尚未定稿的答卷数。

### AI 评阅建议

教师对已交卷答卷发起，只调用文本/图像模型，建议保存为 `QuizSuggestion`，**不写正式分数**。建议是逐题的 JSON 行，通过 SSE（`stream: true`）逐题推送，或同步返回。

- 已有答案键的客观题保留自动得分，建议只解释依据。选择题把下标 `raw` 同时附上 `selected_options`（字母与选项文字），避免模型把下标当作答数值。
- 只读取该答卷授权的作答图和快照里的公开题图，最多 12 张、单张 ≤ 5 MiB、合计 ≤ 20 MiB；教师私有的整页原卷不传入模型。
- 总时限 240 秒，输出 ≤ 100000 字符，每题评语 ≤ 5000 字，分数 0 到满分、最多两位小数，或为 `null`（模型无法判断时）。缺题、重复题号、非法分值、超时都不形成完整建议。
- 同一答卷同时只能有一个生成中的建议（409）；超过 5 分钟仍在运行的会被标为中断。完成前再次核对教师身份和评分版本，版本变了就作废。
- 教师在批改页逐题采纳到评分草稿，仍须自己保存才形成正式成绩。原因是模型对手写、公式和无参考答案的题可能判断错误。

## 接口

路由全表见 [api.md](../api.md)。除特别说明外，题库、来源、题组、配图接口仅限本课程教师，且只能操作本人所有的对象。

### 题库、导入与题组

| 路由 | 方法 | 行为 |
| --- | --- | --- |
| `courses/{id}/questions/` | GET | 本人题库，每页 20，`next_page`；筛选 `q`（≤ 200 字）、`kind`、`answer_state`（`present`/`missing`）、`active`、`group_id`、`point_id`，非法参数 400 |
| `courses/{id}/questions/` | POST | 新建题；可带 `group_id` 加入本人题组；题干 ≤ 20000 字，解析 ≤ 10000 字，知识点 ≤ 20 个且须为本课程启用项 |
| `questions/{id}/` | PUT | 修改题目，`expected_revision` 不一致 409；`active=false` 为停用 |
| `courses/{id}/questions/import/preview/` | POST | 上传模板文件，逐行返回校验结果与 `can_import`，不写库 |
| `courses/{id}/questions/import/commit/` | POST | `request_key`（16–64 位）+ 同一文件；全部通过才写入，任一行错误 422 且不写任何题；同键同文件 200 且 `replayed=true`，同键不同文件 409 |
| `question-import-template/{xlsx\|docx}/` | GET | 下载模板，需登录，只含公共示例 |
| `courses/{id}/question-groups/` | GET / POST | 题组列表（每页 20）/ 新建，标题 1–200 字 |
| `question-groups/{id}/` | PUT | 修改材料、启用状态，并可用 `question_ids` 排序（必须恰好是该组全部子题）；`expected_revision` 不一致 409 |
| `courses/{id}/question-assets/` | POST | 上传配图（PNG/JPEG/WebP，≤ 5 MiB，≤ 2000 万像素），服务端重编码为 PNG（长边缩到 2000×2600 内），返回 `{{asset:ID}}` 标记 |
| `question-assets/{id}/` | GET | 所有者可读全部；学生只能读自己答卷快照里的题干图，解析图要在交卷且 `answers_at` 之后；整页原卷图永远只有所有者可读 |

### 原卷来源（试卷识别）

| 路由 | 方法 | 行为 |
| --- | --- | --- |
| `courses/{id}/exam-sources/` | GET | 本人来源列表，每页 20；`?q=` 按名称搜索，`?archived=1` 看已归档 |
| `courses/{id}/exam-sources/` | POST | multipart `file`（可多张照片）+ `request_key`（16–64 位）。201 创建；同键同文件 200 返回原来源，同键不同文件 409；同一教师在同一课程已有 3 个排队或运行中的来源时 429 |
| `exam-sources/{id}/` | GET | 来源详情：单元、草稿（入库后为题库实时投影）、`bank_versions`、`group_versions`、最近 20 条修改历史 |
| `exam-sources/{id}/` | PUT | 保存草稿：状态为 `ready`/`failed` 时只更新草稿，其余识别中状态 409；已入库时同步更新题库，须带 `bank_versions` 和 `group_versions`，任一过期 409 |
| `exam-sources/{id}/` | POST | `action`：`crop`（框选配图，坐标 0–1000 整数）、`commit`（须 `confirmed=true`）、`retry`、`manual`（放弃识别转人工整理）、`rename`（1–200 字）、`archive`、`restore`；都需 `expected_revision`，`commit` 对已入库来源幂等 |
| `exam-sources/{id}/file/` | GET | 下载原文件，仅所有者，`Cache-Control: private, no-store` |

### 测验与答卷

| 路由 | 方法 | 行为 |
| --- | --- | --- |
| `courses/{id}/quizzes/` | GET / POST | GET：教师看全部，学生看已发布的；POST：教师创建（草稿） |
| `quizzes/{id}/publish/` | POST | `action`：`publish`（默认；会先试组一份卷来校验）、`close`、`grades_publish`、`grades_withdraw` |
| `quizzes/{id}/attempts/` | GET / POST | GET：教师看全部、学生看自己的，每页 20；POST：学生开考，201 新建，200 返回进行中的答卷 |
| `quizzes/{id}/statistics/` | GET | 教师；按冻结试卷分组的题目统计 |
| `quiz-attempts/{id}/` | GET | 本人或教师；答案/解析按可见性裁剪 |
| `quiz-attempts/{id}/answers/` | PUT | 保存答案（见上文幂等规则） |
| `quiz-attempts/{id}/submit/` | POST | 学生交卷 |
| `quiz-attempts/{id}/review/` | POST | 教师整卷复核：`scores` 覆盖全部题，`feedback`（每题 ≤ 5000 字）、`reason`、`expected_revision` |
| `quiz-attempts/{id}/questions/{qid}/review/` | POST | 教师单题复核：`score`、`feedback`、`reason`、`expected_revision`；其余题分数不变 |
| `quiz-attempts/{id}/comparison/` | GET | 教师；`?question_id=`（默认第一题）、`?page=`，每页 20；同一测验、同一冻结试卷、已交卷的全部答卷，按题横向对比 |
| `quiz-attempts/{id}/suggestion/` | GET / POST | 教师；GET 最近 20 条建议；POST 发起评阅，`stream:true` 返回 SSE（`status`/`item`/`complete`/`error`） |
| `quiz-attempts/{id}/images/{qid}/` | POST | 学生上传简答题手写图 |
| `quiz-images/{id}/` | GET | 答卷所有者或任课教师下载 |

### 助手工具

`exam-bank`（试卷识别）和 `question-bank`（教师只读检索题库）是两项教学技能，对应工具 `search_question_bank`（`query` ≤ 200 字，`page` 1–10000）和 `get_exam_source_index`（`source_id`）。每次执行都重新核对教师身份和对象所有权；工具只读，不会通过聊天自动入库、发布或评分。技能目录见 [assistant-and-skills.md](assistant-and-skills.md)。

## 试卷识别流程

上传 PDF / DOCX / TXT / 图片，或按选择顺序把最多 12 张照片合成一份原卷 → `exam-worker` 抽取文字和页面图 → 模型输出结构化草稿 → 校验并保存 → 教师在左右对照的编辑器里校对 → 预览整卷 → 确认入库 → 入库后仍可在同一工作台整卷修改，改动同步到题库 → 组卷时设分。

| 项 | 限制 |
| --- | --- |
| 文件 | ≤ 20 MiB；TXT 须 UTF-8；图片 PNG/JPEG/WebP，≤ 2000 万像素；DOCX；PDF 未加密且 1–12 页；旧 `.doc` 须先转换 |
| 照片试卷 | ≤ 12 张、合计 ≤ 20 MiB，合成 PDF 后同样不超过 20 MiB；PDF 与 Word 不能混入批量上传 |
| 内容 | ≤ 12 个单元，≤ 10 万字，≤ 30 张图；PDF 单页文字 ≤ 2 万字 |
| DOCX | 解压后 ≤ 60 MiB、≤ 1000 个条目；含宏、嵌入对象或外部关系的文件被拒；内嵌图 ≤ 30 张；Word 原生公式以文本标记保留，需教师校对 |
| 草稿 | 1–50 个题组，≤ 100 题；每题答案 ≤ 50 个、选项 ≤ 10 个 |
| 时限 | 模型 ≤ 240 秒，整个任务 ≤ 360 秒，租约 8 分钟；模型输出 ≤ 180000 字符，配图裁剪 ≤ 50 个 |

规则：

- **识别只转录，不解题**。服务端在保存草稿前丢弃模型输出里的答案和解析（把 `answer.values` 清空、`explanation` 置空），也不接受分值字段。原因是首轮测试中模型对 TXT 试卷自行补出了答案，一旦入库就会变成"标准答案"。原卷即使附带答案，也要教师手工补录。
- 整页原卷图（`is_page`）永远只有所有者可读，不能出现在题干里；题干只能引用裁剪后的配图或 DOCX 内嵌图。
- 来源状态：`queued → running → ready | failed → committed`。`running` 超过租约未完成会被标记 `failed`，**不自动重试**，由教师选择 `retry` 或 `manual`；迟到的识别结果因令牌或租约不符被丢弃，不能覆盖教师之后的编辑。
- 确认入库在同一事务内校验整批并写入；已入库的题目被整卷编辑移除时只是停用（保留题号，旧答卷快照不受影响），停用状态不会被普通整卷保存悄悄恢复；归档可恢复，不物理删除。
- 题库和整卷共享同一个版本边界：在题库里改题、增删题、给题组排序，都会更新原卷的版本和索引；过期页面 409，保留本地编辑。

## 数据

| 表（模型） | 说明 |
| --- | --- |
| `Question` | 题库题；`score`、答案可空；`owner`、`group`、`position`、`source`、`source_units`；`revision` 乐观版本（0011、0026、0027） |
| `QuestionGroup` | 共享材料与题组版本；`active` |
| `QuestionAsset` | 配图，含 SHA-256、`is_page`；`PROTECT` 外键，不提供覆盖替换 |
| `ExamSource` | 原文件、草稿 JSON、`mapping`、租约；`unique_exam_upload_key` `(course, owner, request_key)`；`original_name` 为可改显示名（0029），扩展名始终取自存储文件 |
| `ExamPaperEntry` | 原卷与题的有序成员，`source→question` 外键 `PROTECT`；唯一约束 `unique_paper_question`、`unique_paper_position`（0028） |
| `ExamPaperRevision` | 整卷编辑历史，`(source, revision)` 唯一，`schema_version=1`（0028） |
| `Quiz` | `rules` 或 `question_ids` + `question_scores`、窗口、限时、次数、`revision` |
| `QuizAttempt` | 冻结 `snapshot`、`snapshot_hash`、答案、`answer_revision`、`scores`、`feedback`、`grade_revision`；`unique_quiz_attempt` `(quiz, student, number)` |
| `QuizSaveReceipt` | 保存幂等回执，`(attempt, key)` 唯一 |
| `QuizGradeRevision` | 每次评分的历史 |
| `QuizAnswerImage`、`QuizSuggestion` | 手写图与 AI 建议 |
| `QuestionImportBatch` | 模板导入回执，`unique_question_import_key` `(course, actor, key)`（0025） |

草稿 JSON 只用来保存未完成的整理和历史快照，题与来源的引用完整性由 `ExamPaperEntry` 外键保证；旧 `mapping` JSON 保留为接口投影，与索引在同一事务里更新。以后升级草稿结构须通过 `schema_version` 迁移。

锁顺序：测验为 `Quiz → QuizAttempt`（固定选题开考时再取 `Course` 和题目行）；原卷编辑为 `Course → ExamSource`。模型调用、文档解析和图片处理都在事务外。

## 模板导入（旧路径）

面向结构明确的文本和 LaTeX 题目，不调用模型，不猜答案。固定列：题型、题干、选项、答案、分值、解析、知识点；选择题答案可写 A/B/C 标签；知识点须与本课程启用项名称完全相同。≤ 200 题，压缩文件 ≤ 5 MiB，解压后 ≤ 20 MiB。该路径保持严格校验：分值和答案必填，整批全部通过才写入，教师/课程/幂等键唯一。

**不支持的格式**（直接拒绝并给出原因，复杂文档请改用试卷识别或先整理为模板）：PDF、旧版 XLS/DOC、含宏的文件、外部链接、合并或隐藏的单元格与行列、嵌入对象、图片和绘图、扫描件、Word 原生公式、修订痕迹、隐藏文字、域和 altChunk、DTD/实体声明、加密内容、含多个工作表的工作簿。

## 配置

识别、评阅使用应用统一的模型配置，见 [configuration.md](../configuration.md)；`exam-worker` 的容器定义（内存 1 GiB，健康检查 `process_exam_sources --health`）见 [deployment.md](../deployment.md)。测验没有独立的环境变量。

## 已发现的缺陷与修复

| 现象 | 原因 | 修复 | 回归位置 |
| --- | --- | --- | --- |
| 识别 TXT 试卷时，草稿里自带模型编造的答案 | 提示词要求不解题，但模型输出未被服务端约束 | 保存草稿前清空答案和解析 | `core.test_exam_bank` 的 `test_recognition_never_promotes_model_invented_answers_or_scores` |
| 定时扫描里论坛提醒抛异常后，到期交卷等四项被跳过 | 五项扫描放在同一个 `try` 里 | 每项独立 `try`，常驻模式只记录阶段名与异常类型，单次执行仍抛错 | `core.test_scheduled_tasks` 两个用例；见 [reports/review-01.md](../../reports/review-01.md) |
| 新建的无分值题被旧随机规则排除，无法随机组卷 | 旧规则只抽已设分值的题 | 规则可带每题分值，开考时写入快照 | `core.test_quiz` 的 `test_random_rule_scores_unscored_bank_question_at_attempt_start`；见 [reports/review-02.md](../../reports/review-02.md) |
| AI 评阅把选择题的 `raw` 下标当作答数值 | 下标从 0 开始，模型无法区分 | 同时发送 `selected_options`（字母与文字），提示词声明编码 | `core.test_quiz_ai` 的 `test_choice_answers_sent_to_model_include_unambiguous_labels` |
| Word 夹具含两道英文题和嵌入图片中的两道几何题，模型只抽出前两道，状态仍是 `ready` | 模型对图片内的题目漏识别，服务端无法知道应有几题 | 无自动修复；教师在整卷编辑器里补题，或用 `manual` 转人工整理 | 保留在 [reports/exam-bank-evidence.json](../../reports/exam-bank-evidence.json)，无自动用例 |
| 扫描 PDF 的三角形裁图裁掉了 A 标记 | 裁剪框由模型给出，范围不准 | 编辑器提供手动框选重裁 | `core.test_exam_bank` 的 `test_manual_crop_is_private_and_only_creates_selected_figure`；识别结果见证据 JSON |
| TXT 识别首次失败、重试后单次模型调用约 150 秒 | 未查明，怀疑模型网关稳定性 | 失败不自动重放，教师显式重试；保留首次失败与延迟记录 | [reports/model-flash-evidence.json](../../reports/model-flash-evidence.json) |
| 下载模板的路由用 `format` 作参数名，与 DRF 保留参数冲突 | 与 DRF 保留的 `format` 名称冲突 | 路由参数改名为 `file_format` | `core.test_question_import` 的 `test_template_endpoint_is_authenticated_and_downloadable` |

## 已知限制

- 识别没有完整性保证：模型可能漏题、错分题组或裁错图；教师必须对照原卷校对。没有可视化的批量纠错工具。
- 没有听力、文章内多空（`blank_id`）、共用选项池（七选五）；填空题仍是单个输入框。路线图见 [research/question-bank.md](../research/question-bank.md)。
- 随机组卷只抽独立题，不能抽整个题组；题组只能固定选题。
- 模板导入不支持图片和 Word 公式，复杂文档须走试卷识别。
- AI 评阅依附 HTTP 请求（SSE 或同步），不是持久化队列；浏览器断开后生成中断，需重试。
- 定时扫描的五项任务顺序执行，某一项长时间阻塞会延迟其余任务（到期交卷最多晚约一分钟，服务端截止不受影响）。
- 已发布测验不能归档或修改配置。
- 题库不跨教师共享。
- 没有对大题库、大班级并发做压测。

## 如何验证

```bash
# 后端：测验、导入、识别、AI 评阅、定时任务（先 make prepare）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_quiz core.test_quiz_ai core.test_question_import core.test_exam_bank core.test_scheduled_tasks --noinput

# 并发：重复开考与并行交卷只写一份评分
docker compose run --rm --no-deps backend python manage.py test core.test_quiz.QuizConcurrencyTests --noinput

# 前端
cd frontend && npx vitest run tests/quiz.test.ts tests/quizAttempt.test.ts tests/examWorkspace.test.ts tests/questionComparison.test.ts tests/batchQuizReview.test.ts tests/paperImageCropper.test.ts

# exam-worker 健康检查，并单次处理排队中的来源（Compose 已启动）
docker compose exec exam-worker python manage.py process_exam_sources --health
docker compose exec exam-worker python manage.py process_exam_sources
```

需要真实模型和已有教师账号的复验命令（保留结构化结果，不入库不发布）：

```bash
docker compose exec backend python manage.py verify_exam_recognition --real --teacher-email <教师邮箱> --course-id <课程ID> --output /tmp/exam-recognition-evidence.json
docker compose exec backend python manage.py verify_quiz_review --real --teacher-email <教师邮箱> --course-id <课程ID> --attempt-ids <答卷ID,答卷ID> --output /tmp/quiz-review-evidence.json
```

证据索引见 [reports/README.md](../../reports/README.md)。直接相关的记录：[exam-bank-evidence.json](../../reports/exam-bank-evidence.json)（四种格式原卷的识别实验）、[review-exam-bank.md](../../reports/review-exam-bank.md)、[review-editable-paper.md](../../reports/review-editable-paper.md)、[review-quiz-experience.md](../../reports/review-quiz-experience.md)、[review-question-comparison.md](../../reports/review-question-comparison.md)、[review-batch-quiz-review.md](../../reports/review-batch-quiz-review.md)、[risk-concurrency.md](../../reports/risk-concurrency.md)（重复开考与并行交卷）。
