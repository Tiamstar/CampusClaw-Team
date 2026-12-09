## Why

教师和学生每天在课程页面里重复做同几件事：找功能、找待批改的作业、看成绩有没有出、刷新后重填已写的内容。原界面把所有模块平铺在侧栏，没有可分享的地址，操作结果没有统一反馈，批改要逐门课逐份进入，学生要自己翻成绩才知道有没有新成绩。这些问题不涉及业务规则本身，但会让教师批改变慢、学生漏看成绩、已写内容在刷新时丢失。

## What Changes

按领域分为六组能力，需求编号沿用 `UX-0xx`（UX 即 user experience，用户体验）：

| 能力 | 解决的问题 | 需求 |
| --- | --- | --- |
| `course-shell` | 导航分组、稳定页面地址、操作反馈、加载占位、课程首页汇总 | UX-001、002、011、012、014、024 |
| `forum-experience` | 论坛解决方案标记、公开回复搜索与排序、提问前相似提示、草稿恢复、帖子地址 | UX-005、007、008、009、028 |
| `grading-workspace` | 跨课程待批改入口、批改草稿保护、按题对比批改、批量 AI 评阅、错误可恢复 | UX-017、019、020、021、022 |
| `assessment-authoring` | 评分权重校验、组卷设分与草稿恢复、裁图预览、题库组合筛选 | UX-003、004、023、026 |
| `learning-views` | 复习进度、证据型学情概览、错题入口与私有自评 | UX-010、013、015、016 |
| `grade-notifications` | 成绩公开后的站内通知与已读状态 | UX-025 |

原 28 条需求去重合并为 25 条：UX-006（答案保存提示）并入 UX-002；UX-018（测验待批改）并入 UX-017；UX-027（作业入口加载状态）并入 UX-011。与其他 change 重叠的需求不再重复定义规则，只写界面行为并引用原条目：相似帖接口见 FRM-002，评分规则见 QZ-005 与 HW-002，AI 建议规则见 EB-005，学情口径见 GRD-003 与 KNO-003，错题闭环见 FND-004。

## Non-goals

- 不新增业务规则、评分算法或权限；界面隐藏入口不替代服务端授权。
- 不做公告、签到、投票、日历订阅等课堂互动与日程能力；这些功能本学期未实现，没有对应 change。
- 不做服务端渲染、国际化、深色主题与离线使用。
- 不对界面做视觉走查式的像素级规约；只规定可由测试或命令判定的行为。
- 草稿恢复只用浏览器会话存储，不做跨设备同步。
- 不引入新的前端状态管理库或 UI 组件库。
- 本学期未实现，已移出：无（逐条对照代码后，25 条 Requirement 的 Scenario 均已实现，其中 9 项缺自动化测试或视口验证，见 `tasks.md` 的“补测试”与“补验证”任务）。

## Capabilities

### New Capabilities

- `course-shell`、`forum-experience`、`grading-workspace`、`assessment-authoring`、`learning-views`、`grade-notifications`

### Modified Capabilities

无。需求叠加在 `add-core-teaching-loop`（论坛、测验、成绩册、知识图谱）与 `establish-course-foundation`（作业批改与错题）之上，不改动其已有要求。

## Impact

- 前端：`frontend/src/` 的 `router.ts`、`CourseNavigation.vue`、`CourseOverview.vue`、`useToasts.ts`、`ToastStack.vue`、`WorkspaceSkeleton.vue`、`asyncWorkspace.ts`、`NotificationCenter.vue`、`NotificationIndicator.vue`、`GradingCenter.vue`、`QuestionComparison.vue`、`useBatchQuizReview.ts`、`WrongAnswerWorkspace.vue`、`ReviewProgress.vue`、`LearningSummary.vue`、`PaperImageCropper.vue` 等。
- 后端接口：`GET /api/courses/{id}/overview/`、`GET /api/grading-queue/`、`GET /api/quiz-attempts/{id}/comparison/`、`POST /api/quiz-attempts/{id}/questions/{qid}/review/`、`/api/notifications/…`、`PATCH /api/forum/posts/{id}/`、`GET /api/courses/{id}/wrong-answers/`、`POST /api/submission-versions/{id}/wrong-answer-reviews/`、题库与论坛列表的筛选参数。
- 数据：迁移 `0030_forum_resolution`（帖子解决字段）、`0031_wrong_answer_review`（错题自评）、`0032_grade_notification`（成绩通知）。
- 文档：`docs/user-guide.md`、`docs/features/` 下论坛、测验、成绩与学情文档。
- 风险：界面规则分散在多个组件，缺少端到端浏览器测试，窄屏与动画偏好只有样式规则没有自动化验证（见 `tasks.md` 的未勾选项）。
