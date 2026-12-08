## Why

学生提交作业时只能传一个附件，没有文字作答；教师批改后分数立即对学生可见，无法先审后发；教师和学生也不能在页面里直接查看提交的 PDF、图片或 Word 文件。结果是教师需要线下收集补交材料，批改过程中的草稿分数会被学生看到。

## What Changes

- 一次提交可含文字和 0 至 10 个文件（至少一项非空），保留历史版本；旧的单附件字段继续可用，迁移 `0008_homework_review` 把旧附件回填到多文件关联。
- 同一提交标识重放不产生重复版本，标识相同但内容不同返回 409。
- 提交状态四种：未提交、已提交、待批改、已批改。教师保存分数后进入已批改，学生只在教师公开后看到分数与评语，可撤回。
- 评分携带期望修订号，过期返回 409；改分必须填写原因；每次保存与公开、撤回写入修订记录。
- 文件预览与下载共用同一授权：PDF、PNG/JPEG/WebP、DOCX 正文与表格、2 MB 以内 TXT/MD/CSV 可在页面大窗预览，其他格式提示下载。

## Non-goals

- 不做 AI 批改建议、错题本与错题讲解，见 `establish-course-foundation` 的 FND-004。
- 提交后的异步受理（202 与任务状态、停止消费者后的行为、重复投递幂等）见 FND-005，本 change 只规定版本、文件与评分规则。
- 不保留 DOCX 的原始分页、公式与图片排版；不支持 PDF 以外的扫描识别。
- 不调用第三方预览服务。
- 不支持教师对已被学生补交覆盖的旧版本评分或公开。
- 不新增批量评分与跨课程批改入口，见 `ux-foundation`。

## Capabilities

### New Capabilities

- `homework`：文字与多附件版本提交、教师批改与可控公开、文件大窗预览与下载。

### Modified Capabilities

无。与 FND-004（作业批改与错题闭环）、FND-005（异步受理）有交集的部分以它们为准，本 change 的 HW-001、HW-002 是人工批改与公开规则的细化。

## Impact

- 代码：`backend/core/assignment_views.py`、`file_views.py`、`file_access.py`、`views.py`（文件校验）；`frontend/src/AssignmentWorkspace.vue`、`FilePreview.vue`、`homework.css`。
- 接口：`POST /api/assignments/{id}/submit/`、`POST /api/submission-versions/{id}/review/`、`/grade/`、`/publication/`、`GET /api/files/{id}/download/`、`/preview/`。
- 数据：迁移 `0008_homework_review` 新增多文件关联、评分修订表与提交标识、内容指纹字段；旧附件数据回填。
- 风险：新增文字提交会产生没有附件的版本，旧代码无法读取这类版本，回滚见 `design.md`。
