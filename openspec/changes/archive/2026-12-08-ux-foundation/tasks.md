> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`，前端命令在仓库根目录执行。`[x]` 表示仓库内存在对应测试；`[ ]` 表示未完成。标“组员陈述”的验收项只有口头结论，没有原始记录，不等同于可复查的运行证据。reports/ 下的 `review-*.md` 是实现者自审记录，不代替队友验收。

## 1. course-shell

- [x] 1.1 UX-001 导航分组、当前项标记、学生不显示教师入口。
  - verify: `cd frontend && npm test -- tests/courseNavigation.test.ts`
  - evidence: frontend/tests/courseNavigation.test.ts
- [x] 1.2 UX-001 补验证：375 px 宽度下入口换行、无横向滚动。原因：只有 `flex-wrap` 样式规则（`frontend/src/CourseNavigation.vue`），没有视口测试或截图记录。
  - verify: `reports/ui/run-measure.sh`（一次性 `docker run --rm campusclaw-sandbox:local` 的无头 Chromium，视口 375 px，读取 scrollWidth/clientWidth）；规则守卫 `cd frontend && npm test -- tests/uxStyleRules.test.ts`
  - evidence: reports/ui/measure-output.txt 的 `nav-375`（8 个主入口排成 3 行、5 个二级入口均在导航框内、文档 scrollWidth=clientWidth=375，无横向滚动）、reports/ui/nav-375.png、reports/ui/build-measure-pages.mjs、frontend/tests/uxStyleRules.test.ts。说明：页面由真实 `CourseNavigation.vue` 服务端渲染并内联其真实样式，不是完整应用；Chromium 窗口最小 500 px，故在 375 px 宽的 iframe 内量取
- [x] 1.3 UX-002 通知队列：并发显示、错误保留、去重、卸载释放定时器；答案保存 2 秒提示且失败不显示成功。
  - verify: `cd frontend && npm test -- tests/toasts.test.ts tests/quizAttempt.test.ts`
  - evidence: frontend/tests/toasts.test.ts、frontend/tests/quizAttempt.test.ts
- [x] 1.4 UX-002 补测试：同时超过 5 条通知时最早一条被移除。原因：代码有该分支（`useToasts.ts`），`toasts.test.ts` 未覆盖。
  - verify: `cd frontend && npm test -- tests/uxGaps.test.ts`
  - evidence: frontend/tests/uxGaps.test.ts（“UX-002 toast bound”：连续 6 条错误只保留后 5 条，再加 1 条 info 时最早的错误被移除）
- [x] 1.5 UX-011 骨架占位与失败状态不冒充“暂无数据”（学情工作区、作业列表）。
  - verify: `cd frontend && npm test -- tests/workspaceSkeleton.test.ts tests/routing.test.ts`
  - evidence: frontend/tests/workspaceSkeleton.test.ts、frontend/tests/routing.test.ts
- [x] 1.6 UX-011 补验证：减少动态效果偏好下无动画、手机单列。原因：只有样式规则（`WorkspaceSkeleton.vue` 的 `prefers-reduced-motion`），无自动化验证。
  - verify: `reports/ui/run-measure.sh`；规则守卫 `cd frontend && npm test -- tests/uxStyleRules.test.ts`
  - evidence: reports/ui/measure-output.txt 的 `skeleton-375`（animationName=skeleton-shimmer，1 列）、`skeleton-375-reduced`（`--force-prefers-reduced-motion` 下 animationName=none，1 列）、`skeleton-1024`（3 列）、reports/ui/skeleton-375-reduced.png、frontend/tests/uxStyleRules.test.ts。说明：由真实 `WorkspaceSkeleton.vue`（table 形态）渲染并内联其真实样式，375 px 宽度在 iframe 内量取
- [x] 1.7 UX-012 按需加载：占位、失败页含“刷新重试”、离开确认透传。
  - verify: `cd frontend && npm test -- tests/asyncWorkspace.test.ts`
  - evidence: frontend/tests/asyncWorkspace.test.ts
- [x] 1.8 UX-012 补测试：30 秒超时后显示失败页。原因：`asyncWorkspace.ts` 设置了 `timeout:30000`，现有用例只覆盖拒绝加载。
  - verify: `cd frontend && npm test -- tests/uxGaps.test.ts`
  - evidence: frontend/tests/uxGaps.test.ts（“UX-012 async workspace timeout”：fake timers，29999 ms 仍为骨架且无告警，30000 ms 后出现“功能页面未能加载”与“刷新重试”）
- [x] 1.9 UX-014 哈希路由：默认首页、深链接、前进后退、拒绝离开、作业与答卷地址、无权与无效地址、未登录保留目标。
  - verify: `cd frontend && npm test -- tests/routing.test.ts`
  - evidence: frontend/tests/routing.test.ts；reports/review-ux-routing.md
- [x] 1.10 UX-024 课程首页接口：401、非成员 404、405、学生待办与隐私、教师计数与队列一致、GET 不交卷、列表有界与 SELECT 上限、空课程。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_dashboard`
  - evidence: backend/core/test_dashboard.py；reports/review-course-overview.md
- [x] 1.11 UX-024 课程首页界面：截止链接、教师待办计数、加载与空状态、重试与权限撤销、迟到响应隔离。
  - verify: `cd frontend && npm test -- tests/courseOverview.test.ts`
  - evidence: frontend/tests/courseOverview.test.ts

## 2. forum-experience

- [x] 2.1 UX-005 解决与重开（版本冲突 409、他人 403、他班回复 400）、公开回复搜索保持计数与匿名、GET 无写入、外班读取 404（与不存在的帖子相同）。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_forum.ForumResolutionTests`
  - evidence: backend/core/test_forum.py；reports/review-ux-forum-discovery.md
- [x] 2.2 UX-005 前端：用具体回复解决问题并以版本重开。
  - verify: `cd frontend && npm test -- tests/forum.test.ts`
  - evidence: frontend/tests/forum.test.ts
- [x] 2.3 UX-007 相似讨论自动提示（500 毫秒）、返回保留表单、确认后发布、过期响应丢弃、检索失败不阻断。
  - verify: `cd frontend && npm test -- tests/forum.test.ts`
  - evidence: frontend/tests/forum.test.ts；接口侧见 FRM-002 的测试 core.test_forum.ForumTests.test_similar_posts_isolation_and_degradation
- [x] 2.4 UX-008 相关度排序与作者角色筛选、非法角色 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_forum.ForumResolutionTests.test_author_role_and_relevance_search`
  - evidence: backend/core/test_forum.py
- [x] 2.5 UX-009 未发布问题按账号与课程恢复、教师修订恢复但不恢复发布确认。
  - verify: `cd frontend && npm test -- tests/forum.test.ts`
  - evidence: frontend/tests/forum.test.ts；reports/review-ux-forum-drafts.md
- [x] 2.6 UX-009 补测试：服务器原稿变化时不覆盖、会话存储异常时提示、退出登录清除 `campusclaw.forum.` 前缀键。原因：代码有这些分支（`ForumWorkspace.vue`、`auth.ts`），现有用例只覆盖正常恢复与组卷键清除。
  - verify: `cd frontend && npm test -- tests/uxGaps.test.ts`
  - evidence: frontend/tests/uxGaps.test.ts（“UX-009 forum draft storage”：原稿未变时恢复本地修改、原稿变化时显示服务器新原稿且不回写旧修改、sessionStorage.setItem 抛错时提示“浏览器无法保存问题草稿，请勿刷新”与“浏览器无法保存回复编辑，请复制内容后再刷新”、`logoutAuth` 清除全部 `campusclaw.forum.` 键且保留无关键）
- [x] 2.7 UX-028 帖子稳定地址：同步路由、迟到响应隔离、不可访问帖重试同一帖。
  - verify: `cd frontend && npm test -- tests/routing.test.ts tests/forum.test.ts`
  - evidence: frontend/tests/routing.test.ts、frontend/tests/forum.test.ts；reports/review-forum-links.md

## 3. grading-workspace

- [x] 3.1 UX-017 全局批改队列：最新未评分作业版本、测验范围、学生为空、撤销任课后为空、非法 `page` 与 `kind` 返回 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_global_grading_queue_only_teacher_courses_and_latest_ungraded core.test_homework.HomeworkTests.test_grading_queue_quiz_scope_excludes_in_progress_and_finalized`
  - evidence: backend/core/test_homework.py；reports/review-grading-center.md
- [x] 3.2 UX-017 批改中心界面：打开确切学生与答卷、刷新失败可重试、目标学生不在名单时不改选。
  - verify: `cd frontend && npm test -- tests/gradingCenter.test.ts tests/homework.test.ts`
  - evidence: frontend/tests/gradingCenter.test.ts、frontend/tests/homework.test.ts
- [x] 3.3 UX-017 队列按提交时间先后排序（与主键顺序相反的数据），31 条时第 1 页 30 条、`next_page` 为 2，第 2 页 1 条且无下一页；恰 30 条无下一页；非法页码 400。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.GradingQueueOrderAndPagingTests --noinput`
  - evidence: backend/core/test_gap_content.py（`GradingQueueOrderAndPagingTests`）
- [x] 3.4 UX-019 批改草稿切换学生、刷新状态、关闭网页前提示，保存失败保留输入，清空与卸载后不再阻挡。
  - verify: `cd frontend && npm test -- tests/homework.test.ts`
  - evidence: frontend/tests/homework.test.ts
- [x] 3.5 UX-019 补测试：“开始批改”与“切换公开状态”两个入口同样受离开保护。原因：代码调用了 `confirmGradeLeave()`（`AssignmentWorkspace.vue`），现有用例只覆盖切换学生与刷新。
  - verify: `cd frontend && npm test -- tests/uxGaps.test.ts`
  - evidence: frontend/tests/uxGaps.test.ts（“UX-019 grading leave guard”：评分未保存时“开始批改”与“公开成绩”均弹出确认；拒绝则不发请求，确认后才发送 review / publication 请求）
- [x] 3.6 UX-020 按题对比：同冻结试卷分组、分题保存带版本、撤回整卷公开、非法输入 400、过期 409、无权限 403。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz.QuizTests.test_question_comparison_and_revision_checked_partial_grading`
  - evidence: backend/core/test_quiz.py；reports/review-question-comparison.md
- [x] 3.7 UX-020 UX-021 UX-022 按题批改界面：保留被拒分数、仅采用完整建议、切题失败重试同一题、访问丢失的阻断面板。
  - verify: `cd frontend && npm test -- tests/questionComparison.test.ts`
  - evidence: frontend/tests/questionComparison.test.ts
- [x] 3.8 UX-021 批量评阅：恢复已有建议、失败重试、停止后续、评分版本已变化被拒、历史读取期间停止不调用模型、旧编码建议不恢复。
  - verify: `cd frontend && npm test -- tests/batchQuizReview.test.ts`
  - evidence: frontend/tests/batchQuizReview.test.ts；reports/review-batch-quiz-review.md
- [x] 3.9 UX-021 选择题以字母与文字传给模型。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz_ai.QuizAIReviewTests.test_choice_answers_sent_to_model_include_unambiguous_labels`
  - evidence: backend/core/test_quiz_ai.py
- [x] 3.10 UX-022 HTTP 错误保留状态码且 5xx 不泄露响应原文。
  - verify: `cd frontend && npm test -- tests/apiError.test.ts`
  - evidence: frontend/tests/apiError.test.ts；reports/review-request-error-panel.md

## 4. assessment-authoring

- [x] 4.1 UX-003 权重合计实时校验，无效不发 PUT；服务端拒绝非法与过期策略。
  - verify: `(cd frontend && npm test -- tests/gradebook.test.ts) && docker compose run --rm --no-deps backend python manage.py test core.test_gradebook.GradebookTests.test_weight_validation_and_compare_revision`
  - evidence: frontend/tests/gradebook.test.ts、backend/core/test_gradebook.py
- [x] 4.2 UX-004 统一设分不改题库、草稿按账号恢复且不存题干、停用题阻止恢复、退出登录清除组卷键。
  - verify: `cd frontend && npm test -- tests/quiz.test.ts tests/auth.test.ts`
  - evidence: frontend/tests/quiz.test.ts、frontend/tests/auth.test.ts
- [x] 4.3 UX-004 补测试：会话存储异常时显示“浏览器暂时无法保存组卷草稿，请勿刷新页面”。原因：代码有该提示（`QuizWorkspace.vue`），无用例。
  - verify: `cd frontend && npm test -- tests/uxGaps.test.ts`
  - evidence: frontend/tests/uxGaps.test.ts（“UX-004 assembly draft storage failure”：sessionStorage.setItem 抛错时显示“浏览器暂时无法保存组卷草稿，请勿刷新页面”，写入恢复后提示消失且草稿落盘）
- [x] 4.4 UX-023 裁图预览与键盘微调、范围与修订随请求提交、换页重置、替换共享材料配图；非法范围 400、学生 403。
  - verify: `(cd frontend && npm test -- tests/paperImageCropper.test.ts tests/examWorkspace.test.ts) && docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_manual_crop_is_private_and_only_creates_selected_figure`
  - evidence: frontend/tests/paperImageCropper.test.ts、frontend/tests/examWorkspace.test.ts、backend/core/test_exam_bank.py；reports/review-crop-preview.md
- [x] 4.5 UX-026 题库组合筛选与分页不串条件、权限与非法值 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_bank_combined_filters_and_authorization core.test_exam_bank.ExamBankTests.test_bank_filtered_pagination_does_not_mix_results`
  - evidence: backend/core/test_exam_bank.py；reports/review-bank-filters.md
- [x] 4.6 UX-026 前端：翻页沿用已提交条件、重置、搜索失败保留已应用条件。
  - verify: `cd frontend && npm test -- tests/quiz.test.ts`
  - evidence: frontend/tests/quiz.test.ts

## 5. learning-views

- [x] 5.1 UX-010 复习进度只计最新轮次非取消提醒、80% 规则推荐下一步、估时、失效计划不显示进度；教师不请求学生路径。
  - verify: `cd frontend && npm test -- tests/reviewProgress.test.ts tests/review.test.ts`
  - evidence: frontend/tests/reviewProgress.test.ts、frontend/tests/review.test.ts；reports/review-ux-review-progress.md
- [x] 5.2 UX-010 后端计划失效保护：依据变化时确认与完成被拒。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_review.ReviewTests.test_stale_basis_blocks_confirmation_and_completion`
  - evidence: backend/core/test_review.py
- [x] 5.3 UX-013 学情概览：多标签去重、未知不计零、至多三个优先项、空状态；学生无班级视图。
  - verify: `cd frontend && npm test -- tests/learning-summary.test.ts tests/learning.test.ts`
  - evidence: frontend/tests/learning-summary.test.ts、frontend/tests/learning.test.ts；reports/review-ux-learning-summary.md
- [x] 5.4 UX-013 后端口径：未知、待复核与未发布不计零，跨课程与无效分数排除。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_learning`
  - evidence: backend/core/test_learning.py
- [x] 5.5 UX-015 错题入口：只含本人当前公开的逐项错题，教师 403，撤回与补交后为空。
  - verify: `(cd frontend && npm test -- tests/wrongAnswers.test.ts) && docker compose run --rm --no-deps backend python manage.py test core.test_coursework.CourseworkTests.test_personal_wrong_feed_uses_latest_public_revision_and_hides_peers`
  - evidence: frontend/tests/wrongAnswers.test.ts、backend/core/test_coursework.py；reports/review-ux-wrong-answers.md
- [x] 5.6 UX-016 自评保存、版本冲突 409、无效项目、教师 404、撤回后拒绝；前端备注失败保留、迟到轮询不覆盖、未保存离开保护。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_coursework.CourseworkTests.test_student_can_persist_review_state_only_for_current_public_wrong_item && cd frontend && npm test -- tests/coursework.test.ts`
  - evidence: backend/core/test_coursework.py、frontend/tests/coursework.test.ts；reports/review-wrong-answer-state.md
- [x] 5.7 UX-016 备注超过 500 字返回 400（500 字可保存），保存备注不触发模型调用（模型入口均被 patch 并断言未调用）。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.WrongAnswerNoteTests --noinput`
  - evidence: backend/core/test_gap_content.py（`WrongAnswerNoteTests`）

## 6. grade-notifications

- [x] 6.1 UX-025 仅公开时通知且去重、撤回改分补交后隐藏分数、测验按发布事件通知、未完成不通知、读取只读、退课后隐藏、通知失败回滚成绩、分页与 SELECT 上限。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_notifications`
  - evidence: backend/core/test_notifications.py；reports/review-grade-notifications.md
- [x] 6.2 UX-025 通知中心界面：直达确切答卷、已读显式、失败不冒充成功、翻页失败重试同一页、未读数未知、轮询清理。
  - verify: `cd frontend && npm test -- tests/notifications.test.ts`
  - evidence: frontend/tests/notifications.test.ts

## 7. 校验与验收

- [x] 7.1 全部 另一名组员以教师与学生两个账号走通六组能力的主要界面。
  - verify: `(cd frontend && npm test) && docker compose run --rm --no-deps backend python manage.py test core.test_dashboard core.test_notifications core.test_forum core.test_coursework`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md；实现者自审 reports/review-ux-foundation.md
- [x] 7.2 全部 `openspec validate ux-foundation --strict` 通过。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate ux-foundation --strict --no-interactive`
  - evidence: 2026-12-08 本地运行，退出码 0（命令输出 `Change 'ux-foundation' is valid`）
- [x] 7.3 全部 归档（`openspec archive`）。前置的补测试与验证任务已全部完成；2026-12-08 由仓库所有者决定并执行，8 个 change 一并归档。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive ux-foundation -y && ls openspec/specs/course-shell/spec.md`
  - evidence: openspec/changes/archive/2026-12-08-ux-foundation/，生成 openspec/specs/course-shell 等 6 项能力/spec.md；`openspec validate --all --strict --no-interactive` 通过（19 项）

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| UX-001 | 1.1 1.2 |
| UX-002 | 1.3 1.4 |
| UX-003 | 4.1 |
| UX-004 | 4.2 4.3 |
| UX-005 | 2.1 2.2 |
| UX-007 | 2.3 |
| UX-008 | 2.4 |
| UX-009 | 2.5 2.6 |
| UX-010 | 5.1 5.2 |
| UX-011 | 1.5 1.6 |
| UX-012 | 1.7 1.8 |
| UX-013 | 5.3 5.4 |
| UX-014 | 1.9 |
| UX-015 | 5.5 |
| UX-016 | 5.6 5.7 |
| UX-017 | 3.1 3.2 3.3 |
| UX-019 | 3.4 3.5 |
| UX-020 | 3.6 3.7 |
| UX-021 | 3.7 3.8 3.9 |
| UX-022 | 3.7 3.10 |
| UX-023 | 4.4 |
| UX-024 | 1.10 1.11 |
| UX-025 | 6.1 6.2 |
| UX-026 | 4.5 4.6 |
| UX-028 | 2.7 |
