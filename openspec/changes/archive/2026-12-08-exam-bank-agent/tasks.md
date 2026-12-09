> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成。标“组员陈述”的验收项只有口头结论，没有原始记录，不等同于可复查的运行证据。

## 1. 上传与识别

- [x] 1.1 EB-001 上传幂等（同键同文件返回原来源、同键异文件 409）、来源私有（同课程他人 403）、GET 无写入。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_upload_idempotent_owner_private_and_get_readonly`
  - evidence: backend/core/test_exam_bank.py
- [x] 1.2 EB-001 TXT、图片、DOCX、扫描 PDF 解析；13 页 PDF 报“1–12”错误。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_source_parsers_text_scanned_pdf_docx_image_and_limits`
  - evidence: backend/core/test_exam_bank.py
- [x] 1.3 EB-001 多张照片合成同一来源，顺序一致，重复上传幂等。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_multiple_photos_are_one_ordered_idempotent_source`
  - evidence: backend/core/test_exam_bank.py
- [x] 1.4 EB-001 worker 成功、租约过期转 failed、转人工整理、过期版本重试 409。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_worker_failure_manual_retry_and_expired_lease`
  - evidence: backend/core/test_exam_bank.py
- [x] 1.5 EB-001 识别结果清除模型编造的答案、解析与分值。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_recognition_never_promotes_model_invented_answers_or_scores`
  - evidence: backend/core/test_exam_bank.py
- [x] 1.6 EB-001 补测试：上传超 20 MiB、非法 `request_key`、不支持扩展名返回 400，同教师第 4 个排队任务返回 429。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.ExamUploadRejectionTests --noinput`
  - evidence: backend/core/test_gap_core.py
- [x] 1.7 EB-001 四种格式的真实模型识别实验（合成试卷）。
  - verify: `docker compose exec -T backend python manage.py verify_exam_recognition --real --teacher-email <教师邮箱> --course-id <课程 ID> --output /tmp/exam-recognition-evidence.json`（需配置真实模型）
  - evidence: reports/exam-bank-evidence.json、reports/review-exam-bank.md

## 2. 校对与入库

- [x] 2.1 EB-002 空题干 422 且无残留、重复确认幂等、答案可空且题库无分值、他人 403、旧版本 409。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_optional_answers_no_bank_score_atomic_commit_and_revision`
  - evidence: backend/core/test_exam_bank.py
- [x] 2.2 EB-002 来源单元映射错误、外链图片与整页原图引用在入库时被拒。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_bad_source_mapping_and_raw_page_rejected_at_commit`
  - evidence: backend/core/test_exam_bank.py
- [x] 2.3 EB-002 补测试：`commit` 未带 `confirmed: true` 返回 400。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.ExamUploadRejectionTests.test_commit_without_confirmed_true_is_400_and_stores_nothing --noinput`
  - evidence: backend/core/test_gap_core.py
- [x] 2.4 EB-002 前端：答案可缺、保存失败保留编辑且不确认。
  - verify: `cd frontend && npm test -- tests/examWorkspace.test.ts`
  - evidence: frontend/tests/examWorkspace.test.ts

## 3. 题组与组卷

- [x] 3.1 EB-003 组卷必须逐题设分，开考快照冻结且不含答案，修改题库后快照不变，不完整题组报错。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_fixed_groups_exam_scores_and_old_snapshot`
  - evidence: backend/core/test_exam_bank.py
- [x] 3.2 EB-003 题干图、解析图（公布前 403）、整页原图（始终 403）、他人 403。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_public_solution_and_page_asset_authorization`
  - evidence: backend/core/test_exam_bank.py
- [x] 3.3 EB-003 手动建题组与调整题目顺序、缺答案有效。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_manual_group_reordering_and_missing_answers_are_valid`
  - evidence: backend/core/test_exam_bank.py

## 4. 教师题库工具

- [x] 4.1 EB-004 教师检索返回来源索引；角色被改为学生后再次调用抛 `PermissionError`。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_bank_tool_checks_teacher_and_owner_each_execution`
  - evidence: backend/core/test_exam_bank.py

## 5. AI 评阅建议

- [x] 5.1 EB-005 流式建议不写成绩、学生 403、无效分数失败且不泄露模型输出、运行中重复 409、评分版本变化后失败。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz_ai`
  - evidence: backend/core/test_quiz_ai.py
- [x] 5.2 EB-005 前端：流式建议仅在完整完成后可采用，保存正式成绩后建议失效。
  - verify: `cd frontend && npm test -- tests/quizAttempt.test.ts tests/questionComparison.test.ts`
  - evidence: frontend/tests/quizAttempt.test.ts、frontend/tests/questionComparison.test.ts

## 6. 整卷编辑

- [x] 6.1 EB-006 整卷保存保持题 ID、移除题只停用、旧题库版本 409、引用外部题 ID 返回 422。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_committed_paper_edits_keep_ids_soft_remove_and_reject_stale_bank core.test_exam_bank.ExamBankTests.test_paper_edit_foreign_ids_and_whole_batch_validation`
  - evidence: backend/core/test_exam_bank.py
- [x] 6.2 EB-006 题库增删改同步整卷成员与版本。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_bank_crud_updates_paper_membership_and_revision`
  - evidence: backend/core/test_exam_bank.py
- [x] 6.3 EB-006 归档、归档状态保存 409、恢复与重命名保留原文件和题库。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_archive_restore_rename_preserve_original_file_and_bank`
  - evidence: backend/core/test_exam_bank.py
- [x] 6.4 EB-006 手动裁剪：精确范围、非法范围 400、学生 403。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank.ExamBankTests.test_manual_crop_is_private_and_only_creates_selected_figure`
  - evidence: backend/core/test_exam_bank.py
- [x] 6.5 EB-006 前端：整卷保存冲突保留本地编辑、裁剪插入与替换共享材料配图、对象 URL 随卸载释放。
  - verify: `cd frontend && npm test -- tests/examWorkspace.test.ts tests/paperImageCropper.test.ts`
  - evidence: frontend/tests/examWorkspace.test.ts、frontend/tests/paperImageCropper.test.ts
- [x] 6.6 EB-001 `exam-worker` 容器健康检查通过
  - verify: `docker compose up -d --wait exam-worker && docker compose exec -T exam-worker python manage.py process_exam_sources --health`
  - evidence: reports/runtime-drills.md 第 4 节（`healthy`，`--health` 退出 0）

## 7. 校验与验收

- [x] 7.1 另一名组员独立复核：上传一份真实试卷，走通识别、校对、入库、组卷、作答。实现者自审另见 reports/review-exam-bank.md。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_exam_bank core.test_quiz_ai`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md；实现者自审 reports/review-exam-bank.md
- [x] 7.2 `openspec validate exam-bank-agent --strict` 通过。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate exam-bank-agent --strict --no-interactive`
  - evidence: 2026-12-08 本地运行，退出码 0（命令输出 `Change 'exam-bank-agent' is valid`）
- [x] 7.3 归档（`openspec archive`）。前置的补测试与运行验证（1.6、2.3、6.6）已完成；2026-12-08 由仓库所有者决定并执行，8 个 change 一并归档。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive exam-bank-agent -y && ls openspec/specs/exam-bank/spec.md`
  - evidence: openspec/changes/archive/2026-12-08-exam-bank-agent/，生成 openspec/specs/exam-bank/spec.md；`openspec validate --all --strict --no-interactive` 通过（19 项）

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| EB-001 | 1.1 1.2 1.3 1.4 1.5 1.6 1.7 6.6 |
| EB-002 | 2.1 2.2 2.3 2.4 |
| EB-003 | 3.1 3.2 3.3 |
| EB-004 | 4.1 |
| EB-005 | 5.1 5.2 |
| EB-006 | 6.1 6.2 6.3 6.4 6.5 |
