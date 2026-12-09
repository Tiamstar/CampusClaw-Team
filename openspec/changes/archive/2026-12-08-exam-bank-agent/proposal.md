## Why

教师手里的试卷多是 Word、PDF、扫描件或手机照片，只能一题一题手工录入题库才能组卷；现有批量导入只接受固定的 XLSX/DOCX 文本模板，识别不了带图、带共享材料（如阅读理解）的试卷。教师需要把整份试卷转成可校对的图文题组草稿，确认后入库并按完整题组组卷。

## What Changes

- 教师在课程内上传试卷（TXT、PNG/JPEG/WebP、DOCX、PDF，或最多 12 张照片合成的一份试卷），服务端保存原文件并由后台 worker 调用模型识别为待校对草稿；识别结果不自动入库、不自动发布。
- 草稿保存来源单元（页或段）、图像与题目的双向索引；教师校对修改、手动裁剪配图后明确确认，一次事务入库，生成有序题组与题目。
- 入库后可整卷继续编辑，保存带版本校验，题库与原卷交替修改不互相覆盖；可归档与恢复原卷。
- 题库不要求分值，分值在组卷时逐题设置；开考时冻结材料、图像引用、子题顺序与评分规则。
- 课程助手增加教师私有题库检索与来源索引工具，只读。
- 教师可对已交卷答卷请求逐题 AI 评阅建议，建议不改变自动分也不写正式成绩。

## Non-goals

- 不承诺任意文件格式、超过 12 页或 20 MiB 的试卷、完美 OCR 或模型语义正确性；漏题与裁图错误由教师校对。
- 不做文章内多空分别计分、听力题、统计等值抽组。
- 不让识别结果自动发布考试或决定正式成绩。
- 不让助手通过聊天自动入库或发布。
- 客观题自动评分、教师复核与发布规则不在本 change，见 `add-core-teaching-loop` 的 QZ-005。
- 按题对比批改、批量评阅等界面行为见 `ux-foundation`。
- 本学期未实现，已移出：无（逐条对照代码后，EB-001 至 EB-006 的 Requirement 与 Scenario 均已实现，其中 3 项缺自动化测试或运行记录，见 `tasks.md` 的“补测试”任务与 6.6）。

## Capabilities

### New Capabilities

- `exam-bank`：试卷上传识别、校对入库、图文题组组卷、教师题库工具、AI 评阅建议、整卷持续编辑。

### Modified Capabilities

无。与 QZ-002（发布规则与试卷快照）、QZ-005（确定性评分）、QZ-008（批量导入）相邻：本 change 的题组与分值规则叠加在它们之上，旧题、文本模板导入与旧答卷不受影响。

## Impact

- 代码：`backend/core/exam_service.py`、`exam_views.py`、`quiz_models.py`（`ExamSource`、`QuestionGroup`、`QuestionAsset`、`ExamPaperEntry`）、`quiz_ai.py`、`agent_runtime.py`（`search_question_bank` 等工具）、`management/commands/process_exam_sources.py`；`frontend/src/ExamWorkspace.vue`、`PaperImageCropper.vue`。
- 接口：`/api/courses/{id}/exam-sources/`、`/api/exam-sources/{id}/`（含 `file/`）、`/api/courses/{id}/question-assets/`、`/api/question-assets/{id}/`、`/api/courses/{id}/question-groups/`、`/api/question-groups/{id}/`、`/api/quiz-attempts/{id}/suggestion/`。
- 数据：迁移 `0026_exam_bank_agent`、`0027_bank_optional_answers_exam_scores`、`0028_editable_paper_index`、`0029_original_exam_filename`。
- 部署：Compose 新增 `exam-worker` 服务（`process_exam_sources --loop`，内存上限 1 GiB）。
- 风险：识别质量依赖模型，漏题与配图错位需教师校对；大题库与多班并发组卷未做容量压测。
