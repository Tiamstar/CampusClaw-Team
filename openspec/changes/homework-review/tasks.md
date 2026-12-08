> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成或待队友验收。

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
- [ ] 1.4 HW-001 补测试：教师或非本课程成员调用提交接口返回 403。原因：代码有该检查（`member(..., 'student')`），无对应用例。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework`（用例待新增）
- [ ] 1.5 HW-001 迁移 `0008_homework_review` 对旧附件回填的验证。原因：仓库内没有该迁移的备份恢复演练记录，也没有迁移测试。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework_migration`（用例待新增）

## 2. 批改与公开

- [x] 2.1 HW-002 四种状态、保存不公开、公开与撤回、改分需原因、补交后旧版本评分与公开返回 409。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_grading_release_revoke_and_resubmit`
  - evidence: backend/core/test_homework.py
- [x] 2.2 HW-002 非法分数返回 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_validation_and_atomic_file_rollback`
  - evidence: backend/core/test_homework.py
- [ ] 2.3 HW-002 补测试：学生调用 `grade`、`publication` 返回 403 并写入 `grade.write.denied`。原因：现有用例只覆盖学生调用 `review`。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework`（用例待新增）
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
- [ ] 3.3 HW-003 补测试：非课程成员请求提交文件返回 403、请求课程资料返回 404。原因：`authorized_file` 有该分支，无对应用例。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework`（用例待新增）

## 4. 校验与验收

- [ ] 4.1 另一名组员独立复核本 change 并登记结果。待队友验收。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework`
- [ ] 4.2 `openspec validate homework-review --strict` 通过。归档前再执行一次。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate homework-review --strict --no-interactive`
- [ ] 4.3 4.1 完成后归档。待队友验收。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive homework-review -y && ls openspec/specs/homework/spec.md`

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| HW-001 | 1.1 1.2 1.3 1.4 1.5 |
| HW-002 | 2.1 2.2 2.3 2.4 2.5 |
| HW-003 | 3.1 3.2 3.3 |
