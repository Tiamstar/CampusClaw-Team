> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成。标“组员陈述”的验收项只有口头结论，没有原始记录，不等同于可复查的运行证据。

## 1. 提交与版本

- [x] 1.1 HW-001 文字、多附件、混合提交；同键同内容 200、同键异内容 409；截止后新内容 403、截止后同键重放 200；同班他人 403。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_text_files_mixed_and_retry`
  - evidence: backend/core/test_homework.py
- [x] 1.2 HW-001 空提交、超长文字、超过 10 个附件、非法扩展名返回 400；异常时事务回滚且无残留文件。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_validation_and_atomic_file_rollback`
  - evidence: backend/core/test_homework.py
- [x] 1.3 HW-001 前端：文字与多文件在一次请求提交并带重试键。
  - verify: `cd frontend && npm test -- tests/homework.test.ts`
  - evidence: frontend/tests/homework.test.ts
- [x] 1.4 HW-001 教师调用提交接口返回 403，非本课程成员返回 404（与不存在的作业相同）。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_o3 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_error_contract.NonMemberLooksLikeMissingTests core.test_error_contract.NonMemberLooksLikeMissingTests.test_teacher_cannot_submit_and_stays_403_inside_own_course`
  - evidence: backend/core/test_error_contract.py（`OBJECT_ENDPOINTS` 含 `POST /api/assignments/{assignment}/submit/`）
- [x] 1.5 HW-001 迁移 `0008_homework_review` 对旧附件回填：回滚到 0007 写入旧附件，迁移到 0008 后进入 `files` 关系；无附件的版本不产生关系，回填可重复执行。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.HomeworkReviewMigrationTests --noinput`
  - evidence: backend/core/test_gap_content.py（`HomeworkReviewMigrationTests`）

## 2. 批改与公开

- [x] 2.1 HW-002 四种状态、保存不公开、公开与撤回、改分需原因、补交后旧版本评分与公开返回 409。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_grading_release_revoke_and_resubmit`
  - evidence: backend/core/test_homework.py
- [x] 2.2 HW-002 非法分数返回 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_validation_and_atomic_file_rollback`
  - evidence: backend/core/test_homework.py
- [x] 2.3 HW-002 学生调用 `grade`、`publication` 返回 403（只有 `error` 键）并写入 `grade.write.denied`，成绩与修订记录不变。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.GradeWriteDeniedTests --noinput`
  - evidence: backend/core/test_gap_content.py（`GradeWriteDeniedTests`）
- [x] 2.4 HW-002 前端：已批改未公开不显示分数；发布带当前修订号；批改草稿切换、刷新、离开受保护。
  - verify: `cd frontend && npm test -- tests/homework.test.ts`
  - evidence: frontend/tests/homework.test.ts
- [x] 2.5 HW-002 全局批改队列只含本人任教课程的最新未评分版本，学生为空。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_global_grading_queue_only_teacher_courses_and_latest_ungraded`
  - evidence: backend/core/test_homework.py

## 3. 预览与下载

- [x] 3.1 HW-003 PDF、DOCX、PNG、TXT 预览，脚本转义，`.zip` 415，损坏文件 422，同班他人 403。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_preview_formats_and_escaped_content`
  - evidence: backend/core/test_homework.py
- [x] 3.2 HW-003 前端：预览解析失败时仍提供原件下载。
  - verify: `cd frontend && npm test -- tests/homework.test.ts`
  - evidence: frontend/tests/homework.test.ts
- [x] 3.3 HW-003 非课程成员请求提交文件、作业附件与课程资料的下载与预览，均返回 404 且响应体与不存在的文件相同。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_o3 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_error_contract.NonMemberLooksLikeMissingTests.test_object_by_id_is_404_with_missing_body_for_non_members`
  - evidence: backend/core/test_error_contract.py（`OBJECT_ENDPOINTS` 含 `/api/files/{file}/download/`、`/preview/`）

## 4. 创建校验、截止状态与格式提示

- [x] 4.1 HW-004 过去的截止时间返回 400（含 `allow_late`），缺失或不带时区的截止时间返回 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.AssignmentCreationTests`
  - evidence: backend/core/test_content_management.py
- [x] 4.2 HW-004 列表与详情的 `is_past_due`、`is_closed`、`effective_extensions`、`extensions_restricted` 由服务端计算，已截止作业拒绝提交。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.ClosedStateTests`
  - evidence: backend/core/test_content_management.py
- [x] 4.3 HW-004 附件与资料格式被拒时文案列出支持格式，详情的 `effective_extensions` 不改写已存设置。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.ExtensionHintTests`
  - evidence: backend/core/test_content_management.py
- [x] 4.4 HW-004 前端：以服务端 `is_closed` 显示“已截止”并禁用提交控件，允许迟交者保持可提交，限定格式时显示“支持格式”。
  - verify: `cd frontend && npm test -- tests/assignmentClosed.test.ts`
  - evidence: frontend/tests/assignmentClosed.test.ts

## 5. 删除作业与资料

- [x] 5.1 HW-005 教师删除无提交的作业：204、附件文件删除、审计、再次访问 404。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.AssignmentDeleteTests.test_teacher_deletes_assignment_and_attachment_with_audit`
  - evidence: backend/core/test_content_management.py
- [x] 5.2 HW-005 作业删除的学生 403、外班 404（与不存在的作业相同）、匿名 401、被降级教师 403、已有提交 409 且数据不变。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.AssignmentDeleteTests`
  - evidence: backend/core/test_content_management.py
- [x] 5.3 HW-005 教师删除资料连同索引与文件，写审计；学生 403、外班 404、匿名 401。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.MaterialDeleteTests.test_teacher_deletes_material_index_and_file_with_audit core.test_content_management.MaterialDeleteTests.test_student_outsider_and_anonymous_are_refused`
  - evidence: backend/core/test_content_management.py
- [x] 5.4 HW-005 有运行中索引任务或被图谱引用的资料返回 409，不返回 500，数据保留。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_content_management.MaterialDeleteTests.test_active_index_task_blocks_deletion_with_409 core.test_content_management.MaterialDeleteTests.test_material_linked_to_graph_returns_409_instead_of_server_error`
  - evidence: backend/core/test_content_management.py

## 6. 校验与验收

- [x] 6.1 另一名组员独立复核本 change。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework core.test_content_management`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md
- [x] 6.2 `openspec validate homework-review --strict` 通过。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate homework-review --strict --no-interactive`
  - evidence: 2026-12-08 本地运行，退出码 0（命令输出 `Change 'homework-review' is valid`）
- [x] 6.3 归档（`openspec archive`）。前置的补测试（1.5、2.3）已完成；2026-12-08 由仓库所有者决定并执行，8 个 change 一并归档。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive homework-review -y && ls openspec/specs/homework/spec.md`
  - evidence: openspec/changes/archive/2026-12-08-homework-review/，生成 openspec/specs/homework/spec.md；`openspec validate --all --strict --no-interactive` 通过（19 项）

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| HW-001 | 1.1 1.2 1.3 1.4 1.5 |
| HW-002 | 2.1 2.2 2.3 2.4 2.5 |
| HW-003 | 3.1 3.2 3.3 |
| HW-004 | 4.1 4.2 4.3 4.4 |
| HW-005 | 5.1 5.2 5.3 5.4 |
