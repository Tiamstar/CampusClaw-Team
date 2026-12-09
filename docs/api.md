# 接口总表

写给对接前端、写接口用例或排查权限问题的开发者：列出 `backend/core/urls.py`（128 条）与 `backend/campus/urls.py`（站点级 3 条）的全部路由，以及每条路由的权限要求。各接口的请求字段、限额和失败路径见“文档”列指向的功能文档，本表不重复。

## 约定

| 项 | 规则 |
| --- | --- |
| 前缀 | `core/urls.py` 的路由都挂在 `/api/` 下，表中路径省略该前缀；`{x}` 对应 urls.py 中的 `<int:x>` |
| 认证 | 默认 `IsAuthenticated` + JWT Bearer，未登录 401。仅 `csrf/`、`auth/code/`、`auth/register/`、`auth/login/`、`auth/reset/`、`auth/refresh/` 公开 |
| 错误体 | 只有一个键：`{"error": "原因"}`，文案为固定中文，不含内部模型名或英文默认文案。字段校验 400，课程成员但角色不够 403，对象不存在或非课程成员 404，版本、状态或幂等冲突 409，限流 429 |
| 非成员 | 不属于该课程的账号按 ID 访问课程级或资源级接口，一律 404，响应体固定为 `{"error":"资源不存在或无权访问"}`，与不存在的 ID 完全相同；撤权后同理。同课程内非所有者（他人答卷、他人提交文件、他人复习计划）仍是 403。原因见 [architecture.md](architecture.md#权限校验的位置) |
| `/api/` 兜底 | 未匹配的路径（含非整数路径参数）返回 404 JSON，未捕获异常返回 500 JSON `{"error":"服务暂时不可用，请稍后重试"}`；nginx 的 414、400、413、502–504 也返回 JSON。实现 `backend/core/errors.py`，用例 `core.test_error_contract` |
| 请求体 | 经 `forum_views.api_view` 的写接口要求 JSON 对象，数组或标量返回 400 |
| 分页 | 列表一般每页 20 条，用 `?page=` 与响应里的 `next_page`；审计事件用 `before` 游标 |
| 乐观锁 | 修改类接口带整数 `expected_revision`（评分用评分版本，图谱用图谱版本），不一致返回 409 |
| 异步任务 | 创建后立即返回 201 或 202，状态通过任务详情接口轮询；GET 不触发模型调用，也不写业务表 |
| 请求号 | 每个 `/api/` 响应带 `X-Request-ID`，同一个号写入审计事件 |

权限列的角色词：公开（无需登录）、登录、成员（本课程任一角色）、教师、学生、本人（资源属主）。权限列写成员的角色要求；非成员的 404 见上表，个别行只为强调才重复。表中 403 均指课程成员角色不够或同课程内非所有者。

## 常用请求体

下列字段来自视图代码。未知字段会被静默忽略，拼错不会报错。

| 接口 | 请求体 | 说明 |
| --- | --- | --- |
| `POST auth/login/` | JSON `{"email", "password"}` | 返回 `access`、`refresh` |
| `POST agent/threads/` | JSON `{"course_id"?, "title"?}` | 创建对话线程；`course_id` 须是本人所属课程，否则 404；标题缺省为“新对话” |
| `POST agent/threads/{id}/messages/stream/` | JSON `{"content", "use_course_materials"?, "attachments"?}` | `content` 为问题文本，空则 400“消息不能为空”；`use_course_materials` 缺省取课程助手的 `use_knowledge` 配置（新课程默认 false，即默认不检索讲义）；`attachments` 为本人在本课程上传的附件 ID 数组。响应是 SSE，`message_end` 事件含 `citations` |
| `POST assignments/{id}/submit/` | multipart：`text_content`（≤ 50 000 字）、`files`（可多个，最多 10 个）；请求头 `Idempotency-Key` 或字段 `submission_key`（1–64 位，只允许字母、数字、下划线、连字符，否则 400“提交标识无效”） | 首次返回 202 与 `task_id`；同键同内容重放返回 200 与原任务；同键内容不同返回 409；文字与附件都为空返回 400 |
| `GET courses/{id}/knowledge/search/` | 查询参数 `q`、`mode`（`keyword`、`vector`、`hybrid`，默认 `hybrid`） | `q` 为空或含 NUL 字符返回 400；`vector` 在嵌入服务不可用时返回 503，`hybrid` 此时降级为关键字结果（200）；关键字检索的子串兜底和 mock 嵌入见 [materials](features/materials.md#检索) |
| `POST courses/{id}/assignments/` | multipart 或 JSON：`title`（≤ 200 字）、`due_at`（带时区，须晚于当前时间，否则 400“截止时间必须晚于当前时间，请重新选择”）、`description`、`allow_late`、`allowed_extensions`（逗号分隔，空为不限）、`max_file_size_mb`（1–50）、`max_score`、可选 `file` | 201；字段与限额见 [coursework](features/coursework.md) |
| `DELETE assignments/{id}/` | 无请求体 | 任课教师；204。已有学生提交 409；学生 403；非成员或不存在 404；写审计 `assignment.delete` |
| `DELETE materials/{id}/` | 无请求体 | 任课教师；204，同时删除片段、向量、索引任务、附件记录与文件。有排队或运行中的索引任务 409；被知识图谱引用 409；学生 403；非成员或不存在 404；写审计 `material.delete` |

## 认证与账号

受保护路由要求 `Authorization: Bearer <access>`；access 有效期 5 分钟，refresh 7 天，轮换后旧 refresh 令牌入黑名单。限流规则见 [security.md](security.md)。

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET | `csrf/` | `views.csrf` | 公开；写入 CSRF cookie | 本表 |
| POST | `auth/code/` | `views.send_code` | 公开；按 IP 与邮箱限流，429 | 本表 |
| POST | `auth/register/` | `views.register` | 公开；需邮箱验证码 | 本表 |
| POST | `auth/login/` | `views.sign_in` | 公开；按 IP 与邮箱限流，错误统一为 400 | 本表 |
| POST | `auth/refresh/` | `TokenRefreshView` | 公开（simplejwt 默认视图，凭 refresh 令牌） | 本表 |
| POST | `auth/logout/` | `views.sign_out` | 登录；令牌不属于当前用户 403 | 本表 |
| POST | `auth/reset/` | `views.reset_password` | 公开；需邮箱验证码 | 本表 |
| GET | `me/` | `views.me` | 登录 | 本表 |
| POST | `teacher-invite/redeem/` | `views.redeem_invite` | 登录；邀请码一次性，行锁消费，置 `can_create_course` | 本表 |

## 课程、成员与通知

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, POST | `courses/` | `views.courses` | 登录；GET 仅返回自己加入的课程；POST 需 `can_create_course`，否则 403 | 本表 |
| POST | `courses/join/` | `views.join_course` | 登录；凭课程码加入为学生，已加入报错 | 本表 |
| GET | `courses/{course_id}/` | `views.course_detail` | 成员 | 本表 |
| GET | `courses/{course_id}/icon/` | `views.course_icon` | 成员 | 本表 |
| POST | `courses/{course_id}/code/reset/` | `views.reset_join_code` | 教师 | 本表 |
| GET | `courses/{course_id}/members/` | `views.members` | 成员；仅教师可见成员邮箱 | 本表 |
| GET | `courses/{course_id}/overview/` | `dashboard_views.overview` | 成员；教师与学生返回不同视图 | 本表 |
| GET | `notifications/` | `notification_views.inbox` | 本人；每页 20 条 | 本表 |
| GET | `notifications/unread-count/` | `notification_views.unread_count` | 本人 | 本表 |
| POST | `notifications/read-all/` | `notification_views.mark_all_read` | 本人 | 本表 |
| POST | `notifications/{notification_id}/read/` | `notification_views.mark_read` | 本人；他人的通知 404 | 本表 |

## 资料、索引与检索

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, POST | `courses/{course_id}/materials/` | `views.materials` | GET 成员；POST 教师，202 | [materials](features/materials.md) |
| DELETE | `materials/{material_id}/` | `views.material_detail` | 教师；204，409 条件见上节 | [materials](features/materials.md) |
| GET | `files/{file_id}/download/` | `views.download_file` | 按文件归属：资料仅本课程成员，作业附件与提交仅教师及提交人本人；非成员 404，成员无权访问该文件 403 | [materials](features/materials.md) |
| GET | `files/{file_id}/preview/` | `file_views.preview_file` | 同 download | [materials](features/materials.md) |
| GET | `materials/{material_id}/preview/` | `agent_views.material_preview` | 成员（非成员 404）；未建立索引 404 | [materials](features/materials.md) |
| GET | `courses/{course_id}/knowledge/search/` | `agent_views.knowledge_search` | 成员（非成员 404） | [materials](features/materials.md) |
| POST | `courses/{course_id}/knowledge/reindex/` | `agent_views.reindex_course` | 教师；202 | [materials](features/materials.md) |
| POST | `materials/{material_id}/reindex/` | `agent_views.reindex_material` | 教师；202 | [materials](features/materials.md) |
| GET | `materials/{material_id}/index-tasks/` | `index_views.task_history` | 教师；学生 403 | [materials](features/materials.md) |
| GET, POST | `index-tasks/{task_id}/` | `index_views.task_detail` | 教师；POST 为 cancel/retry；撤权 403 | [materials](features/materials.md) |

## 助手、技能与工具

`agent/*` 视图用 `agent_auth_required`（JWT，豁免 CSRF），不走 DRF 权限类；线程、运行、产物只对属主可见，课程线程另需仍是成员。

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, POST | `agent/threads/` | `agent_views.threads` | 登录；仅本人线程；指定课程时须为成员（非成员 404） | [assistant](features/assistant-and-skills.md) |
| GET | `agent/threads/{thread_id}/messages/` | `agent_views.thread_messages` | 线程属主；否则 404 | [assistant](features/assistant-and-skills.md) |
| POST | `agent/threads/{thread_id}/messages/stream/` | `agent_views.agent_stream` | 线程属主；SSE 流式 | [assistant](features/assistant-and-skills.md) |
| POST | `agent/threads/{thread_id}/artifacts/` | `agent_views.create_artifact_view` | 线程属主；生成 PDF/DOCX | [assistant](features/assistant-and-skills.md) |
| GET | `agent/threads/{thread_id}/traces/` | `platform_views.traces` | 线程属主；最近 20 次运行 | [observability](features/observability.md) |
| POST | `agent/threads/{thread_id}/tool-test/` | `platform_views.tool_test` | 线程属主；工具须已绑定到本课程助手 | [assistant](features/assistant-and-skills.md) |
| GET | `agent/threads/{thread_id}/confirmations/` | `confirmation_views.confirmations` | 线程属主；最近 30 条 | [mcp](features/mcp.md) |
| POST | `agent/threads/{thread_id}/confirmations/{confirmation_id}/` | `confirmation_views.action` | 确认的属主；仅 confirm/reject，已处理 409 | [mcp](features/mcp.md) |
| POST | `agent/attachments/` | `agent_views.upload_attachment` | 登录；课程附件须为成员（非成员 404）；≤ 25 MB | [assistant](features/assistant-and-skills.md) |
| POST | `agent/runs/{run_id}/cancel/` | `agent_views.cancel_run` | 运行所属线程的属主 | [assistant](features/assistant-and-skills.md) |
| GET | `agent/artifacts/{artifact_id}/download/` | `agent_views.artifact_download` | 产物属主 | [assistant](features/assistant-and-skills.md) |
| GET | `agent/artifacts/{artifact_id}/preview/` | `agent_views.artifact_preview` | 产物属主；响应带沙箱 CSP | [assistant](features/assistant-and-skills.md) |
| GET | `agent/artifacts/{artifact_id}/source/` | `agent_views.artifact_source` | 产物属主；仅 HTML 产物 | [assistant](features/assistant-and-skills.md) |
| GET | `agent/catalog/` | `platform_views.catalog` | 登录；返回应用方向、技能目录与是否可管理 MCP | [assistant](features/assistant-and-skills.md) |
| POST | `agent/skills/upload/` | `platform_views.skill_upload` | 登录；上传私有技能，201 | [assistant](features/assistant-and-skills.md) |
| GET, DELETE | `agent/skills/{skill_id}/` | `platform_views.skill_detail` | 登录；内置技能不可删除（400） | [assistant](features/assistant-and-skills.md) |
| GET | `agent/tools/` | `agent_views.tools` | 登录；内置工具清单 | [assistant](features/assistant-and-skills.md) |
| POST | `agent/tools/{tool_name}/execute/` | `agent_views.execute_tool` | 线程属主；按课程成员与教师身份限定可用工具 | [assistant](features/assistant-and-skills.md) |
| GET | `agent/platform-tools/` | `platform_views.platform_tools` | 登录；共享 MCP 服务的工具清单 | [mcp](features/mcp.md) |
| GET, POST | `agent/mcp/` | `platform_views.servers` | 管理角色（教师或可建课者）；仅本人的服务 | [mcp](features/mcp.md) |
| GET, DELETE | `agent/mcp/{server_id}/` | `platform_views.servers` | 管理角色；仅本人的服务 | [mcp](features/mcp.md) |
| GET, PUT | `courses/{course_id}/assistant/` | `platform_views.assistant_config` | GET 成员（非成员 404）；PUT 教师，`expected_revision` 冲突 409，写入时重查教师身份 | [assistant](features/assistant-and-skills.md) |

## 作业、批改与错题

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, POST | `courses/{course_id}/assignments/` | `assignment_views.assignments` | GET 成员；POST 教师，201；响应含 `is_past_due`、`is_closed`、`effective_extensions`、`extensions_restricted` | [coursework](features/coursework.md) |
| GET, DELETE | `assignments/{assignment_id}/` | `assignment_views.assignment_detail` | GET 成员，字段同列表；DELETE 教师，204，见上节 | [coursework](features/coursework.md) |
| GET | `assignments/{assignment_id}/submissions/` | `assignment_views.submissions` | 教师；学生 403 | [coursework](features/coursework.md) |
| POST | `assignments/{assignment_id}/submit/` | `assignment_views.submit` | 学生；202 + 任务；`submission_key` 幂等 | [coursework](features/coursework.md) |
| GET | `submission-tasks/{task_id}/` | `assignment_views.submission_task` | 提交人本人或教师；其余 404 | [coursework](features/coursework.md) |
| POST | `submission-versions/{version_id}/review/` | `assignment_views.start_review` | 教师 | [coursework](features/coursework.md) |
| POST | `submission-versions/{version_id}/grade/` | `assignment_views.grade_submission` | 教师；写入时重查教师身份，版本冲突 409 | [coursework](features/coursework.md) |
| POST | `submission-versions/{version_id}/publication/` | `assignment_views.publish_grade` | 教师 | [coursework](features/coursework.md) |
| GET | `grading-queue/` | `assignment_views.grading_queue` | 登录；只列出本人任教课程的待批改项，无任教课程时为空；`kind` 取 assignment 或 quiz | [coursework](features/coursework.md) |
| GET, POST | `courses/{course_id}/coursework-settings/` | `coursework_views.settings` | GET 成员；POST 教师（非成员 404） | [coursework](features/coursework.md) |
| GET, POST | `courses/{course_id}/guidance-tasks/` | `coursework_views.guidance_tasks` | 成员（非成员 404）；创建者自己的任务 | [coursework](features/coursework.md) |
| GET, POST | `submission-versions/{version_id}/ai-tasks/` | `coursework_views.version_tasks` | 教师；学生仅限本人提交的讲解任务；其余 404 | [coursework](features/coursework.md) |
| GET, POST | `coursework-tasks/{task_id}/` | `coursework_views.task_detail` | 教师；或任务创建者；其余 404 | [coursework](features/coursework.md) |
| GET | `courses/{course_id}/wrong-answers/` | `coursework_views.wrong_answers` | 学生本人；教师 403 | [coursework](features/coursework.md) |
| GET, POST | `submission-versions/{version_id}/wrong-answer-reviews/` | `coursework_views.wrong_answer_reviews` | 学生本人；其余 404 | [coursework](features/coursework.md) |

## 测验、题库与试卷识别

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, POST | `courses/{course_id}/questions/` | `quiz_views.questions` | 教师，仅本人题目 | [quiz](features/quiz-and-question-bank.md) |
| POST | `courses/{course_id}/questions/import/preview/` | `quiz_views.question_import_preview` | 教师 | [quiz](features/quiz-and-question-bank.md) |
| POST | `courses/{course_id}/questions/import/commit/` | `quiz_views.question_import_commit` | 教师；幂等键 16–64 位 | [quiz](features/quiz-and-question-bank.md) |
| GET | `question-import-template/{file_format}/` | `quiz_views.question_import_template` | 登录；`xlsx` 或 `docx` | [quiz](features/quiz-and-question-bank.md) |
| PUT | `questions/{question_id}/` | `quiz_views.question_detail` | 教师且为题目所有者，否则 403 | [quiz](features/quiz-and-question-bank.md) |
| GET, POST | `courses/{course_id}/quizzes/` | `quiz_views.quizzes` | GET 成员，学生看不到草稿；POST 教师 | [quiz](features/quiz-and-question-bank.md) |
| POST | `quizzes/{quiz_id}/publish/` | `quiz_views.publish_quiz` | 教师；`action`=publish/close/grades_publish/grades_withdraw | [quiz](features/quiz-and-question-bank.md) |
| GET, POST | `quizzes/{quiz_id}/attempts/` | `quiz_views.attempts` | GET 成员，学生仅本人；POST 学生（教师 403），201 | [quiz](features/quiz-and-question-bank.md) |
| GET | `quizzes/{quiz_id}/statistics/` | `quiz_views.statistics` | 教师 | [quiz](features/quiz-and-question-bank.md) |
| GET | `quiz-attempts/{attempt_id}/` | `quiz_views.attempt_detail` | 教师或答卷本人；他人 403 | [quiz](features/quiz-and-question-bank.md) |
| PUT | `quiz-attempts/{attempt_id}/answers/` | `quiz_views.save_answers` | 答卷本人；教师 403；需幂等键与 `answer_revision` | [quiz](features/quiz-and-question-bank.md) |
| POST | `quiz-attempts/{attempt_id}/submit/` | `quiz_views.submit` | 答卷本人；教师 403 | [quiz](features/quiz-and-question-bank.md) |
| POST | `quiz-attempts/{attempt_id}/review/` | `quiz_views.review` | 教师；整卷改分，`expected` 评分版本 | [quiz](features/quiz-and-question-bank.md) |
| POST | `quiz-attempts/{attempt_id}/questions/{question_id}/review/` | `quiz_views.review_question` | 教师；单题改分 | [quiz](features/quiz-and-question-bank.md) |
| GET | `quiz-attempts/{attempt_id}/comparison/` | `quiz_views.comparison` | 教师；同题跨答卷对比 | [quiz](features/quiz-and-question-bank.md) |
| GET, POST | `quiz-attempts/{attempt_id}/suggestion/` | `quiz_views.suggestion` | 教师；AI 评阅建议 | [quiz](features/quiz-and-question-bank.md) |
| POST | `quiz-attempts/{attempt_id}/images/{question_id}/` | `quiz_views.upload_image` | 答卷本人；简答题手写图，≤ 5 MiB，每题 ≤ 10 张 | [quiz](features/quiz-and-question-bank.md) |
| GET | `quiz-images/{image_id}/` | `quiz_views.answer_image` | 教师或答卷本人 | [quiz](features/quiz-and-question-bank.md) |
| GET, POST | `courses/{course_id}/exam-sources/` | `exam_views.sources` | 教师，仅本人上传的试卷 | [quiz](features/quiz-and-question-bank.md) |
| GET, PUT, POST | `exam-sources/{source_id}/` | `exam_views.source_detail` | 教师且为所有者 | [quiz](features/quiz-and-question-bank.md) |
| GET | `exam-sources/{source_id}/file/` | `exam_views.source_file` | 教师且为所有者 | [quiz](features/quiz-and-question-bank.md) |
| POST | `courses/{course_id}/question-assets/` | `exam_views.upload_asset` | 教师 | [quiz](features/quiz-and-question-bank.md) |
| GET | `question-assets/{asset_id}/` | `exam_views.asset_file` | 所有者教师；学生仅限本人答卷快照引用的配图（解析配图需已交卷且到答案公布时间），整页原卷图仅所有者；否则 403 | [quiz](features/quiz-and-question-bank.md) |
| GET, POST | `courses/{course_id}/question-groups/` | `exam_views.groups` | 教师，仅本人题组 | [quiz](features/quiz-and-question-bank.md) |
| PUT | `question-groups/{group_id}/` | `exam_views.group_detail` | 教师且为所有者，否则 403 | [quiz](features/quiz-and-question-bank.md) |

## 论坛

论坛、测验、成绩、图谱、复习、诊断共用 `forum_views.access`（调用 `errors.require_member`）：非成员 404，角色不符 403。

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, PUT | `courses/{course_id}/forum/settings/` | `forum_views.config` | GET 成员；PUT 教师，`expected_revision` | [forum](features/forum.md) |
| GET, POST | `courses/{course_id}/forum/points/` | `forum_views.points` | GET 成员；POST 教师 | [forum](features/forum.md) |
| GET, POST | `courses/{course_id}/forum/posts/` | `forum_views.posts` | 成员；POST 201，可匿名（仅对同学隐藏） | [forum](features/forum.md) |
| GET | `courses/{course_id}/forum/similar/` | `forum_views.similar` | 成员 | [forum](features/forum.md) |
| GET | `courses/{course_id}/forum/todos/` | `forum_views.todos` | 教师；仅本人待办 | [forum](features/forum.md) |
| GET, PATCH | `forum/posts/{post_id}/` | `forum_views.post_detail` | GET 成员；PATCH 提问者或教师（标记解决） | [forum](features/forum.md) |
| GET, POST | `forum/posts/{post_id}/replies/` | `forum_views.replies` | 成员；教师回复记为教师答复 | [forum](features/forum.md) |
| GET, POST | `forum/posts/{post_id}/drafts/` | `forum_views.drafts` | 教师；POST 生成 AI 草稿，同帖同时仅一条运行中 | [forum](features/forum.md) |
| POST | `forum/drafts/{draft_id}/publish/` | `forum_views.publish_draft` | 教师；须 `confirm=true` | [forum](features/forum.md) |

## 成绩册与学情

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, PUT | `courses/{course_id}/grade-policy/` | `gradebook_views.policy` | 教师；PUT 需 `expected_revision`，课程行锁 | [grades](features/grades-and-learning.md) |
| GET, POST | `courses/{course_id}/gradebook/` | `gradebook_views.gradebook` | GET 成员：教师得全班与快照，学生仅本人已发布行；POST 教师，新建 201，已存在 200 | [grades](features/grades-and-learning.md) |
| POST | `grade-snapshots/{snapshot_id}/publication/` | `gradebook_views.publication` | 教师；`published` 布尔 | [grades](features/grades-and-learning.md) |
| GET | `grade-snapshots/{snapshot_id}/export/` | `gradebook_views.export` | 教师；XLSX 下载 | [grades](features/grades-and-learning.md) |
| GET | `courses/{course_id}/learning/` | `learning_views.analytics` | 教师查全班或指定学生；学生仅本人，查他人或未公开评分 403 | [grades](features/grades-and-learning.md) |
| GET, PUT | `courses/{course_id}/diagnostic-settings/` | `diagnostic_views.settings` | 教师；PUT 需 `expected_revision` | [grades](features/grades-and-learning.md) |
| GET, POST | `courses/{course_id}/diagnostic-reports/` | `diagnostic_views.reports` | GET：教师看本人发起的，学生看本人已发布的；POST 教师，201，学生 403 | [grades](features/grades-and-learning.md) |
| GET | `diagnostic-reports/{report_id}/` | `diagnostic_views.detail` | 发起教师；或目标学生且报告已发布、依据未过期 | [grades](features/grades-and-learning.md) |
| POST | `diagnostic-reports/{report_id}/action/` | `diagnostic_views.action` | 发起教师；`action`=review/publish/cancel/withdraw | [grades](features/grades-and-learning.md) |
| POST | `diagnostic-reports/{report_id}/revise/` | `diagnostic_views.revise` | 发起教师 | [grades](features/grades-and-learning.md) |
| GET | `diagnostic-reports/{report_id}/versions/` | `diagnostic_views.versions` | 发起教师；每页 20 条 | [grades](features/grades-and-learning.md) |
| GET | `diagnostic-versions/{version_id}/{kind}/` | `diagnostic_views.version_file` | 发起教师；或目标学生且为已发布版本；`kind`=html/pdf；依据过期 409 | [grades](features/grades-and-learning.md) |
| POST（GET、DELETE 返回 405） | `mcp/course-data/` | `data_mcp.endpoint` | JWT Bearer；每次工具调用重查成员与角色 | [mcp](features/mcp.md) |

## 知识图谱与复习路径

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET | `courses/{course_id}/graph/` | `graph_views.graph` | 成员；教师默认班级均值，学生仅本人 | [graph](features/knowledge-graph-and-review.md) |
| GET, PUT | `courses/{course_id}/graph/config/` | `graph_views.config` | 教师；`expected_revision` | [graph](features/knowledge-graph-and-review.md) |
| GET, POST | `courses/{course_id}/graph/candidates/` | `graph_views.candidates` | 教师；POST 同步抽取，201，同课程同时仅一个 running | [graph](features/knowledge-graph-and-review.md) |
| POST | `courses/{course_id}/graph/resources/` | `graph_views.link` | 教师；挂接资料到知识点，需图谱 `expected_revision` | [graph](features/knowledge-graph-and-review.md) |
| GET | `courses/{course_id}/graph/versions/` | `graph_views.versions` | 教师；每页 20 条 | [graph](features/knowledge-graph-and-review.md) |
| POST | `graph/candidates/{candidate_id}/review/` | `graph_views.review` | 教师；`action`=approve/reject/cancel | [graph](features/knowledge-graph-and-review.md) |
| PUT | `graph/points/{point_id}/` | `graph_views.point_edit` | 教师；改名或停用，需图谱版本 | [graph](features/knowledge-graph-and-review.md) |
| GET | `graph/points/{point_id}/resources/` | `graph_views.resources` | 成员；学生看不到题库资源 | [graph](features/knowledge-graph-and-review.md) |
| GET, POST | `courses/{course_id}/review-plans/` | `review_views.plans` | 学生本人；教师 403；POST 201，同时仅一个排队或执行中 | [graph](features/knowledge-graph-and-review.md) |
| GET | `review-plans/{plan_id}/` | `review_views.detail` | 计划属主；教师与他人 403 | [graph](features/knowledge-graph-and-review.md) |
| POST | `review-plans/{plan_id}/action/` | `review_views.action` | 计划属主；`action`=confirm/reschedule/cancel | [graph](features/knowledge-graph-and-review.md) |
| POST | `review-reminders/{reminder_id}/` | `review_views.reminder` | 计划属主；`action`=complete/cancel | [graph](features/knowledge-graph-and-review.md) |

## 观测与审计

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET | `courses/{course_id}/skill-monitor/` | `telemetry_views.skill_monitor` | 教师；学生 403；`hours`=1/6/24/168 | [observability](features/observability.md) |
| GET | `courses/{course_id}/audit-events/` | `audit_views.events` | 教师；学生 403；游标分页 | [observability](features/observability.md) |

## 站点级（`campus/urls.py`）

| 方法 | 路径 | 视图 | 权限 | 文档 |
| --- | --- | --- | --- | --- |
| GET, POST | `/admin/` | `admin.site.urls` | Django 管理后台；`is_staff`；用于创建教师邀请码；带 `Cf-Connecting-Ip` 头的请求（经 Cloudflare 隧道）由 nginx 直接返回 404，见 [deployment.md](deployment.md#公网访问cloudflare-隧道) | 本表 |
| GET | `/health/` | `core.health.ready` | 公开；就绪检查，数据库不可用返回 503 | 本表 |
| GET | `/health/live/` | `core.health.live` | 公开；存活检查 | 本表 |

## 如何验证

确认本表覆盖 urls.py 里的每一条路由（输出 `missing: []` 为通过）：

```bash
python3 -I - <<'EOF'
import re
urls = open('backend/core/urls.py').read()
doc = open('docs/api.md').read()
paths = re.findall(r"path\(\s*['\"]([^'\"]*)['\"]", urls)
norm = lambda p: re.sub(r'<\w+:(\w+)>', r'{\1}', p)
missing = [p for p in paths if '`' + norm(p) + '`' not in doc]
print(len(paths), 'routes; missing:', missing)
EOF
```

权限列对应的回归用例：

| 范围 | 用例 |
| --- | --- |
| 成绩册、学情、图谱、复习、诊断的角色与越权 | `backend/core/test_gradebook.py`、`test_learning.py`、`test_graph.py`、`test_review.py`、`test_diagnostic.py` |
| 课程数据 MCP 的鉴权与逐次重查 | `backend/core/test_data_mcp.py` |
| 索引任务与工具执行的越权 | [reports/risk-authz.md](../reports/risk-authz.md) 列出的两条用例 |

运行方式见各功能文档的“如何验证”，证据索引见 [reports/README.md](../reports/README.md)。

## 已知限制

- 成员校验函数仍有多份实现，见 [security.md](security.md#已知限制)。
- `agent_auth_required` 视图（`agent/*`、资料检索与重建）不经 DRF，没有请求体模式校验，也不进入 DRF 的方法白名单；不支持的方法由视图自行返回 405，个别只读视图对未声明的方法不设限。
- 没有 OpenAPI 文件。本表由 urls.py 手工核对，改路由时必须同步修改本表；验证脚本只能发现遗漏，发现不了权限描述过期。
