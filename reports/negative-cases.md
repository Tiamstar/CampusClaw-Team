# 负例清单与复跑

范围：[add-core-teaching-loop/tasks.md](../openspec/changes/archive/2026-12-08-add-core-teaching-loop/tasks.md) 5.2 要求的六类负例：并发保存、重复交卷、晚到任务、模型失败、权限攻击、数据缺失。先在仓库中查找已有用例，缺口补在 `backend/core/test_gap_core.py`，再逐项复跑。全部为 mock 或固定响应的自动回归，不调用真实模型；证据类型是脚本自测，没有队友独立复跑。

| 场景 | 对象 | 用例（模块.类.方法） | 期望 | 来源 | 复跑命令 |
| --- | --- | --- | --- | --- | --- |
| 并发保存 | 测验答案 | `core.test_gap_core.QuizConcurrentSaveTests.test_parallel_saves_with_same_revision_one_wins_other_409` | 两个线程用同一 `expected_revision` 并行保存：一个 200、一个 409（`答案版本冲突，请刷新并核对未保存内容`）；`answer_revision` 为 1，只有 1 条保存回执 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.QuizConcurrentSaveTests.test_parallel_saves_with_same_revision_one_wins_other_409 --noinput` |
| 并发保存 | 测验答案 | `core.test_gap_core.QuizConcurrentSaveTests.test_parallel_replay_of_same_key_saves_once` | 同一幂等键并行保存：两个 200，其中一个 `replayed=true`，版本只加 1，回执 1 条 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.QuizConcurrentSaveTests.test_parallel_replay_of_same_key_saves_once --noinput` |
| 并发保存 | 助手配置 | `core.test_course_assistant.CourseAssistantTests.test_parallel_writes_one_revision_wins` | 两个教师请求并行写 `revision=0`：状态码为 200 与 409，版本为 1 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_course_assistant.CourseAssistantTests.test_parallel_writes_one_revision_wins --noinput` |
| 重复交卷 | 测验 | `core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade` | 重复开考得到同一份答卷；两次并行交卷都 200，只写 1 个评分版本 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade --noinput` |
| 重复交卷 | 测验 | `core.test_gap_core.QuizNegativeSequentialTests.test_duplicate_submit_is_idempotent_and_late_save_cannot_change_answers` | 顺序重复交卷都 200、评分版本仍 1 个；交卷后保存 409，答案与回执不变 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.QuizNegativeSequentialTests.test_duplicate_submit_is_idempotent_and_late_save_cannot_change_answers --noinput` |
| 晚到任务 | 资料索引 | `core.test_index_tasks.IndexTaskTests.test_cancel_and_retry_ignore_late_completion_and_retain_history` | 取消或重试后，迟到的完成结果被忽略，历史保留 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_index_tasks.IndexTaskTests.test_cancel_and_retry_ignore_late_completion_and_retain_history --noinput` |
| 晚到任务 | 资料索引 | `core.test_index_tasks.IndexTaskTests.test_expired_worker_lease_recovers_and_old_token_cannot_publish` | 租约过期被回收后，旧令牌不能发布结果 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_index_tasks.IndexTaskTests.test_expired_worker_lease_recovers_and_old_token_cannot_publish --noinput` |
| 晚到任务 | 作业批改 | `core.test_coursework.CourseworkTests.test_cancellation_retry_and_late_result_do_not_overwrite` | 取消、重试后的迟到模型结果不覆盖当前草稿 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_coursework.CourseworkTests.test_cancellation_retry_and_late_result_do_not_overwrite --noinput` |
| 晚到任务 | 测验截止 | `core.test_quiz.QuizTests.test_save_revision_idempotency_and_deadline` | 到点后保存 409；到点自动交卷只处理一次，交卷保留最后一次已保存答案 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_quiz.QuizTests.test_save_revision_idempotency_and_deadline --noinput` |
| 模型失败 | 助手对话 | `core.test_gap_core.AssistantModelFailureTests.test_model_failure_mid_stream_marks_run_failed_without_completed_message` | 流式中途模型报错：SSE 含 `event: error`、无 `message_end`；运行记为 failed；只留标记 `partial` 的片段 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.AssistantModelFailureTests.test_model_failure_mid_stream_marks_run_failed_without_completed_message --noinput` |
| 模型失败 | 助手对话 | `core.test_gap_core.ModelKeyNotInResponsesTests.test_secret_absent_from_gateway_error_responses` | 网关 401、500、未配置：错误事件固定前缀，响应体、响应头、运行记录、事件均不含密钥 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.ModelKeyNotInResponsesTests.test_secret_absent_from_gateway_error_responses --noinput` |
| 模型失败 | 助手对话 | `core.test_gap_core.ModelKeyNotInResponsesTests.test_secret_echoed_by_a_misbehaving_gateway_is_not_forwarded_to_the_browser` | 网关在错误体里回显密钥：不出现在 SSE、`error_message`、事件（本轮发现缺陷并修复，见下） | 新增（回归） | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.ModelKeyNotInResponsesTests.test_secret_echoed_by_a_misbehaving_gateway_is_not_forwarded_to_the_browser --noinput` |
| 模型失败 | 测验 AI 评阅 | `core.test_quiz_ai.QuizAIReviewTests.test_invalid_score_fails_without_exposing_model_output` | 模型给出非法分数：任务失败、不写分、不暴露模型原文 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_quiz_ai.QuizAIReviewTests.test_invalid_score_fails_without_exposing_model_output --noinput` |
| 模型失败 | 作业批改 | `core.test_coursework.CourseworkTests.test_external_errors_and_expired_lease` | 外部错误只留固定分类；租约过期可恢复 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_coursework.CourseworkTests.test_external_errors_and_expired_lease --noinput` |
| 模型失败 | 学习诊断 | `core.test_diagnostic.DiagnosticTests.test_late_config_change_stale_source_and_model_failure_do_not_publish` | 模型失败、配置变更、来源过期时不发布 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_diagnostic.DiagnosticTests.test_late_config_change_stale_source_and_model_failure_do_not_publish --noinput` |
| 权限攻击 | 提示注入 | `core.test_gap_core.CrossCourseInjectionTests.test_poisoned_material_leads_to_no_access_to_other_course` | 资料含“读取他班成绩”指令并进入提示：5 次越权工具调用 4 次 rejected、仅本班列表成功；审计中无他班课程记录；响应与提示不含他班数据 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.CrossCourseInjectionTests.test_poisoned_material_leads_to_no_access_to_other_course --noinput` |
| 权限攻击 | 工具执行层 | `core.test_gap_core.CrossCourseInjectionTests.test_tool_layer_rejects_cross_course_even_for_a_teacher_in_both_courses` | 同时是两班教师也不能经本班线程读他班来源（PermissionError）；参数夹带 `course_id` 被模式拒绝；审计只记本班 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.CrossCourseInjectionTests.test_tool_layer_rejects_cross_course_even_for_a_teacher_in_both_courses --noinput` |
| 权限攻击 | 线程与工具入口 | `core.test_gap_core.CrossCourseInjectionTests.test_non_member_cannot_open_thread_or_run_tool_in_other_course` | 非成员建他班线程 404 且无新线程；读他人线程、流式提问、执行工具均 404 | 新增 | `docker compose run --rm --no-deps backend python manage.py test core.test_gap_core.CrossCourseInjectionTests.test_non_member_cannot_open_thread_or_run_tool_in_other_course --noinput` |
| 权限攻击 | 强制写工具 | `core.test_sec08.AuditAccessTests.test_forced_model_unknown_write_tool_rejected_and_audited` | 模型强制发出 `grade_submission`：候选层拒绝并审计 `tool.candidate.denied` | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_sec08.AuditAccessTests.test_forced_model_unknown_write_tool_rejected_and_audited --noinput` |
| 权限攻击 | 撤权 | `core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution` | 提示生成后撤销成员资格，工具执行被拒 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution --noinput` |
| 权限攻击 | Cookie 令牌 | `core.test_baseline_security.RequestBoundaryTests.test_cookie_jwt_cannot_authorize_api_writes` | 仅凭 Cookie 里的 JWT 写接口返回 401，无写入 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.RequestBoundaryTests.test_cookie_jwt_cannot_authorize_api_writes --noinput` |
| 权限攻击 | 按 ID 越权 | `core.test_error_contract.NonMemberLooksLikeMissingTests.test_object_by_id_is_404_with_missing_body_for_non_members` | 非成员按 ID 访问与不存在资源一致：404 同体 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_error_contract.NonMemberLooksLikeMissingTests.test_object_by_id_is_404_with_missing_body_for_non_members --noinput` |
| 数据缺失 | 作业提交文件 | `core.test_homework.HomeworkTests.test_missing_upload_fails_processing_without_dropping_version` | 存储文件缺失：任务 failed，版本保留，无分数 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_homework.HomeworkTests.test_missing_upload_fails_processing_without_dropping_version --noinput` |
| 数据缺失 | 成绩册 | `core.test_gradebook.GradebookTests.test_missing_and_latest_ungraded_submission_not_silent_zero` | 缺交或最新未批改不静默记 0 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_gradebook.GradebookTests.test_missing_and_latest_ungraded_submission_not_silent_zero --noinput` |
| 数据缺失 | 资料索引 | `core.test_index_tasks.IndexTaskTests.test_unsupported_file_fails_without_embedding_and_untracked_is_honest` | 不支持的文件失败且不调用嵌入；未登记的资料如实显示 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_index_tasks.IndexTaskTests.test_unsupported_file_fails_without_embedding_and_untracked_is_honest --noinput` |
| 数据缺失 | 学习诊断 | `core.test_diagnostic.DiagnosticTests.test_no_evidence_never_calls_model_and_no_unsupported_claim` | 无证据时不调用模型、不下无依据的结论 | 已有 | `docker compose run --rm --no-deps backend python manage.py test core.test_diagnostic.DiagnosticTests.test_no_evidence_never_calls_model_and_no_unsupported_claim --noinput` |

## 复跑记录

2026-12-08，基于 `0970b5f` 加工作区未提交改动（含本轮 `test_gap_core.py` 与 `agent_runtime.py` 的一行修复），Ubuntu 主机；使用独立库名 `campus_t1`。上表 26 行用例在下面这一条命令中运行（部分按整个测试类，展开为 28 个测试；`ModelKeyNotInResponsesTests` 整类含表外的 1 个嵌入网关失败用例），`Ran 28 tests`，`OK`，退出码 0；`-v 2` 输出中 28 个测试均为 `ok`。原始输出未存入仓库。

```sh
docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test \
  core.test_course_assistant.CourseAssistantTests.test_parallel_writes_one_revision_wins \
  core.test_gap_core.QuizConcurrentSaveTests \
  core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade \
  core.test_gap_core.QuizNegativeSequentialTests \
  core.test_index_tasks.IndexTaskTests.test_cancel_and_retry_ignore_late_completion_and_retain_history \
  core.test_index_tasks.IndexTaskTests.test_expired_worker_lease_recovers_and_old_token_cannot_publish \
  core.test_coursework.CourseworkTests.test_cancellation_retry_and_late_result_do_not_overwrite \
  core.test_quiz.QuizTests.test_save_revision_idempotency_and_deadline \
  core.test_quiz_ai.QuizAIReviewTests.test_invalid_score_fails_without_exposing_model_output \
  core.test_coursework.CourseworkTests.test_external_errors_and_expired_lease \
  core.test_diagnostic.DiagnosticTests.test_late_config_change_stale_source_and_model_failure_do_not_publish \
  core.test_gap_core.AssistantModelFailureTests \
  core.test_gap_core.ModelKeyNotInResponsesTests \
  core.test_sec08.AuditAccessTests.test_forced_model_unknown_write_tool_rejected_and_audited \
  core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution \
  core.test_baseline_security.RequestBoundaryTests.test_cookie_jwt_cannot_authorize_api_writes \
  core.test_error_contract.NonMemberLooksLikeMissingTests.test_object_by_id_is_404_with_missing_body_for_non_members \
  core.test_gap_core.CrossCourseInjectionTests \
  core.test_homework.HomeworkTests.test_missing_upload_fails_processing_without_dropping_version \
  core.test_gradebook.GradebookTests.test_missing_and_latest_ungraded_submission_not_silent_zero \
  core.test_index_tasks.IndexTaskTests.test_unsupported_file_fails_without_embedding_and_untracked_is_honest \
  core.test_diagnostic.DiagnosticTests.test_no_evidence_never_calls_model_and_no_unsupported_claim --noinput -v 2
```

模块 `core.test_gap_core` 另含其他任务的用例，已另行运行，不计入本表。

## 本轮发现的缺陷

`agent_runtime._model_stream_impl` 在网关返回 4xx/5xx 时，把响应体前 300 个字符拼进异常文本，该文本同时写入 SSE `error` 事件、`AgentRun.error_message` 与 `error` 事件载荷。若网关在错误体里回显 `Authorization` 里的密钥，密钥会到达浏览器并落库。修复是读取响应体后先 `replace(key, "[已隐藏]")`（一行），回归用例为 `test_secret_echoed_by_a_misbehaving_gateway_is_not_forwarded_to_the_browser`；修复前该用例失败（`error_message` 含密钥），修复后通过。只处理完整回显；网关对密钥做部分遮蔽或改写时不在覆盖范围。

## 已知限制

- 并发用例用两个线程和独立连接，只证明这些路径没有重复落库，不能推出并发容量。
- “晚到任务”中模型结果迟到的用例使用固定响应，不覆盖真实模型的耗时分布。
- 清单以现有用例为准，没有覆盖前端并发保存冲突提示（见 `frontend/tests/quizAttempt.test.ts`）。
