# 需求追踪矩阵

本表写给评审人和新组员：从任一 Requirement ID 找到它所属的 OpenSpec change 与 capability、实现位置（模块与路由）、测试模块、证据报告和当前状态。Requirement 的原文与场景在各 change 的 `specs/<capability>/spec.md`，任务与勾选在同目录上级的 `tasks.md`。

## 状态含义

| 状态 | 判定 |
| --- | --- |
| 已实现 | 需求的各场景在代码中都有实现，主要场景（含权限与失败路径）有自动化测试；个别分支缺用例或缺复测的，在状态格和 `tasks.md` 的"补测试"任务中跟踪 |
| 部分 | 需求中已保留的场景有一个以上缺少能判定它的运行证据（例如远端 CI、分支保护、整机演练、容器镜像检查），原因写在状态格中 |

代码中没有实现的 Requirement 与场景已从规约、任务和本表中删除，不在表中保留“未做”行；删除清单见各 change 的 `proposal.md` Non-goals 与文末变更记录。

状态只描述实现与自测，不含队友独立验收；验收记录见 [验收方案](acceptance.md)。证据报告的路径以 [reports/README.md](../reports/README.md) 为准。

共 89 条 Requirement：已实现 85，部分 4（FND-005、DLV-003、DLV-004、BASE-003）。

## 矩阵

### establish-course-foundation：课程底座与 AI 平台、安全交付

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [FND-001](../openspec/changes/establish-course-foundation/specs/course-core/spec.md) 身份与课程成员授权 | `course-core` | `views.member`、`file_access.py`、`audit.py`；`/api/auth/*`、`/api/me/`、`/api/courses/<id>/*` | `core.tests`、`core.test_baseline_security`、`core.test_platform` | `reports/risk-authz.md` | 已实现 |
| [FND-002](../openspec/changes/establish-course-foundation/specs/course-core/spec.md) 讲义入库与带来源检索 | `course-core` | `index_service.py`、`index_views.py`、`views.materials`；`/api/courses/<id>/materials/`、`/api/courses/<id>/knowledge/search/`、`/api/index-tasks/<id>/`；index-worker | `core.test_index_tasks`、`core.test_keyword_index`；`frontend/tests/materialIndex.test.ts` | `reports/risk-transaction.md` | 已实现 |
| [FND-003](../openspec/changes/establish-course-foundation/specs/course-core/spec.md) 助手配置与可追溯对话 | `course-core` | `platform_views.assistant_config`、`agent_views`；`/api/courses/<id>/assistant/`、`/api/agent/threads/*` | `core.test_course_assistant`、`core.test_platform` | — | 已实现 |
| [FND-004](../openspec/changes/establish-course-foundation/specs/course-core/spec.md) 作业批改与错题闭环 | `course-core` | `assignment_views.py`、`coursework_views.py`、`coursework_service.py`；`/api/assignments/*`、`/api/submission-versions/<id>/(grade|publication|ai-tasks)/`、`/api/courses/<id>/wrong-answers/`；coursework-worker | `core.test_coursework`、`core.test_homework`；`frontend/tests/coursework.test.ts`、`homework.test.ts` | `reports/review-wrong-answer-state.md` | 已实现 |
| [FND-005](../openspec/changes/establish-course-foundation/specs/course-core/spec.md) 作业提交的异步受理与三判据 | `course-core` | `submission_processing.py`；`POST /api/assignments/<id>/submit/`、`GET /api/submission-tasks/<id>/`；coursework-worker | `core.test_homework`、`core.test_gap_core.SubmissionParallelClaimTests` | `reports/review-04.md` | 部分：并发认领用例已补（tasks 1.6）；缺停消费者整机演练、P95 对比压测（tasks 1.7–1.8） |
| [AI-001](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) 统一模型调用与失败反馈 | `ai-platform` | `agent_runtime.model_stream`、模型配置（`MODEL_*` 环境变量） | `core.test_model_protocols`、`core.test_gap_core.ModelKeyNotInResponsesTests` | `reports/review-model-configuration.md` | 已实现（响应不含密钥的断言见 tasks 2.2） |
| [AI-002](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) RAG 来源与未命中处理 | `ai-platform` | `agent_runtime.py`、`index_service.py`；`/api/courses/<id>/knowledge/search/`、`/api/agent/threads/<id>/messages/stream/` | `core.tests`、`core.test_platform`、`core.test_keyword_index`、`core.test_gap_core.CrossCourseInjectionTests` | `reports/sec08-experiment.md` | 已实现（越权指令的确定性回归见 tasks 2.4；真实模型实验记录见 sec08-experiment） |
| [AI-003](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) 可取消智能体任务 | `ai-platform` | `agent_runtime.py`、`coursework_service.py`、`diagnostic_service.py`；`/api/agent/runs/<id>/cancel/`、`/api/coursework-tasks/<id>/` | `core.test_coursework`、`core.test_diagnostic`、`core.test_teaching_monitor` | — | 已实现 |
| [AI-004](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) 可配置技能 | `ai-platform` | `skill_catalog.py`、`skill_runtime.py`、`teaching_skills/catalog.json`；`/api/agent/catalog/`、`/api/courses/<id>/assistant/` | `core.test_platform`、`core.test_course_assistant`、`core.test_coursework` | `reports/teaching-evaluation.json`、`reports/teaching-update.md` | 已实现 |
| [AI-005](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) MCP 工具授权与写入确认 | `ai-platform` | `tool_confirmation.py`、`confirmation_views.py`、`mcp_client.py`；`/api/agent/threads/<id>/confirmations/*` | `core.test_tool_confirmation`、`core.test_sec08`；`frontend/tests/toolConfirmations.test.ts` | `reports/review-mcp-confirmation.md`、`reports/confirmation-evidence.json` | 已实现 |
| [AI-006](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) 真实用量与教学技能运行监控 | `ai-platform` | `skill_monitor.py`、`latency_metrics.py`、`request_metrics.py`、`model_telemetry.py`、`telemetry_views.py`；`/api/courses/<id>/skill-monitor/`；skill-monitor | `core.test_teaching_monitor`、`core.test_latency_metrics`、`core.test_sustained_alerts`；`frontend/tests/teachingMonitor.test.ts`、`latencyMetrics.test.ts` | `reports/sustained-alerts.md`、`reports/review-latency-monitor.md` | 已实现 |
| [AI-007](../openspec/changes/establish-course-foundation/specs/ai-platform/spec.md) 私有解题引导与真实检索 | `ai-platform` | `coursework_service.enqueue_guidance`、`coursework_views.guidance_tasks`；`/api/courses/<id>/guidance-tasks/` | `core.test_teaching_monitor` | — | 已实现 |
| [SEC-001](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 全链路隔离与最小权限 | `delivery-security` | `views.member`、`file_access.py` 及各模块 `access()`；worker 执行前复核成员 | `core.test_baseline_security`、`core.tests`、`core.test_index_tasks`、`core.test_gradebook`、`core.test_review`、`core.test_error_contract`（非成员一律 404） | `reports/risk-authz.md` | 已实现 |
| [SEC-002](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 文件与富文本安全 | `delivery-security` | `views.validate_file`、`file_views.preview_file`、`index_service`（总时限）、`question_import.py`；前端 `htmlArtifacts.ts`、`mathMarkdown.ts` | `core.test_homework`、`core.test_index_tasks`、`core.test_question_import`；`frontend/tests/htmlArtifacts.test.ts`、`mathMarkdown.test.ts`、`forum.test.ts` | — | 已实现 |
| [SEC-003](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 关键操作审计与隐私 | `delivery-security` | `audit.RequestAuditMiddleware`、`audit_views.events`、`models.AuditEvent`、`SubmissionGradeRevision`；`/api/courses/<id>/audit-events/` | `core.test_baseline_security`、`core.test_sec08`、`core.tests`、`core.test_homework` | `reports/review-03.md`、`reports/review-sec08.md` | 已实现 |
| [SEC-004](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) SQL、XSS 与 CSRF 固定反例 | `delivery-security` | `apitest/cases/security-negative.json`、`verify_security_negative` 命令 | `core.test_baseline_security` | `reports/security-negative.md` | 已实现 |
| [SEC-005](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 统一错误体与外班不可探测 | `delivery-security` | `backend/core/errors.py`（`exception_handler`、`require_member`、`api_not_found`、`api_server_error`）、`campus/urls.py`、`frontend/nginx.conf`、`frontend/src/api.ts` | `core.test_error_contract`；`frontend/tests/apiError.test.ts` | `reports/feedback.md`、`reports/public-deployment.md` | 已实现（nginx 层 JSON 错误无自动化用例，见 tasks 3.7） |
| [DLV-001](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 公网访问与 HTTPS | `delivery-security` | `scripts/tunnel.sh`、`make tunnel`、`frontend/nginx.conf`（`/admin/` 经隧道 404）；备选 `deploy/compose.production.yml`、`deploy/Caddyfile`、`scripts/rehearse_https.py` | `core.test_https_deployment`；`scripts/tests/test_production_config.py` | [`reports/public-deployment.md`](../reports/public-deployment.md)、`reports/https-deployment.md` | 已实现：Cloudflare 隧道公网地址已走通四步演示（地址会变，依赖本机运行）；Caddy 生产 HTTPS 为备选，未在公网实测 |
| [DLV-002](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 性能对照与恢复演练证据 | `delivery-security` | `scripts/benchmark.js`、`scripts/rehearse_recovery.py`、`prepare_benchmark` 命令 | `scripts/tests/test_recovery.py` | `reports/bench.md`、`reports/recovery-rehearsal.md`、`reports/recovery-source-selection.md` | 已实现（提交压测数据采自旧的 201 流程，待按 202 流程重测，见 tasks 4.4） |
| [DLV-003](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) CI 门禁与分支保护 | `delivery-security` | `.github/workflows/baseline.yml`、`Makefile`、`scripts/check.py`、`.gitleaks.toml` | `core.test_scheduled_tasks`（先红后绿用例） | `reports/gate-red-green.md`、`reports/pipeline.md` | 部分：CI 配置存在，仓库于 2026-12-08 转到新账号后尚无运行；main 分支保护需所有者设置 |
| [DLV-004](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 容器交付 | `delivery-security` | `docker-compose.yml`、`backend/Dockerfile`、`frontend/Dockerfile`、`scripts/setup_local.py` | `scripts/tests/test_smoke.py` | `reports/boot-reproduce.md` | 部分：Compose 一键启动与健康检查已有；镜像无密钥与缺 `.env` 拒绝启动无运行记录（tasks 4.11）；后端镜像多阶段与非 root 未纳入规约（现为单阶段、root，见 design Risks） |

### add-core-teaching-loop：测验、论坛、成绩册、知识图谱

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [QZ-001](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 五类题与知识点题库 | `quiz` | `quiz_views.questions`、`quiz_models.Question`；`/api/courses/<id>/questions/`、`/api/questions/<id>/`、`/api/quiz-attempts/<id>/images/<qid>/` | `core.test_quiz`；`frontend/tests/quiz.test.ts` | `reports/review-quiz-experience.md` | 已实现 |
| [QZ-002](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 发布规则与开考试卷快照 | `quiz` | `quiz_service.py`（规则、快照）、`quiz_views.quizzes`；`/api/courses/<id>/quizzes/`、`/api/quizzes/<id>/publish/`、`/api/quizzes/<id>/attempts/` | `core.test_quiz`、`core.test_gap_core.QuizOpenWindowTests` | `reports/review-02.md` | 已实现（窗口外与次数用尽的 409 见 tasks 1.3） |
| [QZ-003](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 带版本的自动保存 | `quiz` | `quiz_views.save_answers`、`QuizSaveReceipt`；`/api/quiz-attempts/<id>/answers/` | `core.test_quiz`；`frontend/tests/quizAttempt.test.ts` | — | 已实现 |
| [QZ-004](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 幂等交卷与服务端截止 | `quiz` | `quiz_views.submit`、`quiz_service.expire_attempts`；`/api/quiz-attempts/<id>/submit/`；forum-worker | `core.test_quiz`（`QuizConcurrencyTests`）、`core.test_scheduled_tasks` | `reports/risk-concurrency.md` | 已实现 |
| [QZ-005](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 确定性评分与教师复核 | `quiz` | `quiz_service.record_grade`、`quiz_ai.py`；`/api/quiz-attempts/<id>/(review|suggestion|comparison)/` | `core.test_quiz`、`core.test_quiz_ai`；`frontend/tests/batchQuizReview.test.ts`、`questionComparison.test.ts` | `reports/review-batch-quiz-review.md`、`reports/review-question-comparison.md` | 已实现 |
| [QZ-006](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 发布与学生可见性 | `quiz` | `quiz_views.publish_quiz`、`attempt_detail` | `core.test_quiz` | — | 已实现 |
| [QZ-007](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 题目统计可复算 | `quiz` | `quiz_service.quiz_statistics`；`/api/quizzes/<id>/statistics/` | `core.test_quiz` | — | 已实现 |
| [QZ-008](../openspec/changes/add-core-teaching-loop/specs/quiz/spec.md) 可审阅的批量题库导入 | `quiz` | `question_import.py`、`quiz_views.question_import_*`；`/api/courses/<id>/questions/import/(preview|commit)/`、`/api/question-import-template/<fmt>/` | `core.test_question_import` | `reports/mvp-completion-audit-20261116.md` | 已实现 |
| [FRM-001](../openspec/changes/add-core-teaching-loop/specs/forum/spec.md) 课程讨论与匿名边界 | `forum` | `forum_views.py`、`models.ForumPost`；`/api/courses/<id>/forum/posts/`、`/api/forum/posts/<id>/` | `core.test_forum`；`frontend/tests/forum.test.ts` | `reports/x02.md` | 已实现 |
| [FRM-002](../openspec/changes/add-core-teaching-loop/specs/forum/spec.md) 相似帖提示不阻断提问 | `forum` | `forum_views.similar`；`/api/courses/<id>/forum/similar/` | `core.test_forum` | `reports/x02.md` | 已实现 |
| [FRM-003](../openspec/changes/add-core-teaching-loop/specs/forum/spec.md) 答疑草稿技能与教师发布 | `forum` | `forum_service.py`（草稿与失败码）、`forum_views.drafts`；`/api/forum/posts/<id>/drafts/`、`/api/forum/drafts/<id>/publish/` | `core.test_forum` | `reports/forum-diagnostics.md`、`reports/x02.md` | 已实现 |
| [FRM-004](../openspec/changes/add-core-teaching-loop/specs/forum/spec.md) 未答复提醒可追踪 | `forum` | `forum_service.scan_reminders`、`scan_forum_reminders` 命令；`/api/courses/<id>/forum/todos/`；forum-worker | `core.test_forum`、`core.test_scheduled_tasks` | `reports/review-01.md` | 已实现 |
| [GRD-001](../openspec/changes/add-core-teaching-loop/specs/gradebook/spec.md) 成绩项与确定性汇总 | `gradebook` | `gradebook_service.py`、`gradebook_views.py`；`/api/courses/<id>/grade-policy/`、`/api/courses/<id>/gradebook/` | `core.test_gradebook`；`frontend/tests/gradebook.test.ts` | `reports/x01.md` | 已实现 |
| [GRD-002](../openspec/changes/add-core-teaching-loop/specs/gradebook/spec.md) 成绩发布与 Excel 导出 | `gradebook` | `gradebook_views.publication`、`export`；`/api/grade-snapshots/<id>/(publication|export)/` | `core.test_gradebook` | — | 已实现 |
| [GRD-003](../openspec/changes/add-core-teaching-loop/specs/gradebook/spec.md) 学情展示与数据口径 | `gradebook` | `learning_service.py`、`learning_views.py`；`/api/courses/<id>/learning/` | `core.test_learning`；`frontend/tests/learning.test.ts`、`learning-summary.test.ts` | — | 已实现 |
| [GRD-004](../openspec/changes/add-core-teaching-loop/specs/gradebook/spec.md) 可复核的诊断智能体与报告 | `gradebook` | `diagnostic_service.py`、`diagnostic_views.py`；`/api/courses/<id>/diagnostic-*`、`/api/diagnostic-reports/<id>/*`、`/api/diagnostic-versions/<id>/<kind>/` | `core.test_diagnostic`；`frontend/tests/diagnostic.test.ts` | — | 已实现 |
| [GRD-005](../openspec/changes/add-core-teaching-loop/specs/gradebook/spec.md) 受控只读 MCP 数据工具 | `gradebook` | `data_mcp.py`；`/api/mcp/course-data/` | `core.test_data_mcp` | — | 已实现 |
| [KNO-001](../openspec/changes/add-core-teaching-loop/specs/knowledge/spec.md) 知识点抽取技能与教师校对 | `knowledge` | `graph_service.py`、`graph_views.py`；`/api/courses/<id>/graph/(candidates|config|versions)/`、`/api/graph/candidates/<id>/review/` | `core.test_graph`；`frontend/tests/graph.test.ts` | — | 已实现 |
| [KNO-002](../openspec/changes/add-core-teaching-loop/specs/knowledge/spec.md) 稳定知识点与资源关联 | `knowledge` | `graph_views.point_edit`、`link`；`/api/graph/points/<id>/`、`/api/graph/points/<id>/resources/` | `core.test_graph` | — | 已实现 |
| [KNO-003](../openspec/changes/add-core-teaching-loop/specs/knowledge/spec.md) 可解释掌握度与图谱着色 | `knowledge` | `graph_views.graph`（复用 `learning_service`）；`/api/courses/<id>/graph/` | `core.test_graph`、`core.test_learning` | `reports/x01.md` | 已实现 |
| [KNO-004](../openspec/changes/add-core-teaching-loop/specs/knowledge/spec.md) 受约束复习路径与间隔提醒 | `knowledge` | `review_service.py`、`review_views.py`；`/api/courses/<id>/review-plans/`、`/api/review-plans/<id>/(action)`、`/api/review-reminders/<id>/` | `core.test_review`；`frontend/tests/review.test.ts`、`reviewProgress.test.ts` | `reports/x01.md`、`reports/retained-chain.md` | 已实现 |

### import-personal-baseline：导入个人基线

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [BASE-001](../openspec/changes/import-personal-baseline/specs/baseline-delivery/spec.md) 来源与可重复运行 | `baseline-delivery` | `scripts/setup_local.py`、`Makefile`、`docker-compose.yml`；来源记录见 `docs/history/baseline-v0.1.0.md` | `core.test_acceptance_seed`；`scripts/tests/test_production_config.py`；`scripts/tests/test_setup_local.py` | `reports/boot-reproduce.md`、`reports/review-00-baseline.md` | 已实现 |
| [BASE-002](../openspec/changes/import-personal-baseline/specs/baseline-delivery/spec.md) 请求与工具授权边界 | `baseline-delivery` | `views.py` 请求边界、`agent_views.reindex_*`、`/health/` | `core.test_baseline_security` | `reports/security-fix-log.md` | 已实现 |
| [BASE-003](../openspec/changes/import-personal-baseline/specs/baseline-delivery/spec.md) 检查与交付冒烟 | `baseline-delivery` | `scripts/check.py`、`scripts/smoke.py`、`.github/workflows/baseline.yml` | `scripts/tests/test_smoke.py` | `reports/ci-smoke.md`、`reports/pipeline.md`、`reports/gate-red-green.md` | 部分：转移后 CI 尚无运行（同 DLV-003） |
| [BASE-004](../openspec/changes/import-personal-baseline/specs/baseline-delivery/spec.md) 演示模式讲义检索 | `baseline-delivery` | `agent_runtime.mock_embedding`、`embed_texts`、`keyword_search`、`search`（hybrid 降级）、`index_service.py` | `core.test_mock_embedding`、`core.test_baseline_security`（NUL 返回 400） | — | 已实现 |

### teaching-skill-catalog：教学技能目录

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [EDU-001](../openspec/changes/teaching-skill-catalog/specs/teaching-catalog/spec.md) 教学目录与可追溯来源 | `teaching-catalog` | `skill_catalog.py`、`teaching_skills/catalog.json`（18 项） | `core.test_platform`；`core.test_gap_content` | `reports/teaching-evaluation.json`、`reports/teaching-update.md` | 已实现 |
| [EDU-002](../openspec/changes/teaching-skill-catalog/specs/teaching-catalog/spec.md) 应用推荐与绑定兼容 | `teaching-catalog` | `skill_catalog.APPS`（9 个应用方向）、`platform_views.catalog` | `core.test_platform`；`core.test_gap_content` | `reports/teaching-update.md` | 已实现 |
| [EDU-003](../openspec/changes/teaching-skill-catalog/specs/teaching-catalog/spec.md) 脚本工具与真实服务验证 | `teaching-catalog` | `skill_runtime.py`、`verify_teaching_skills` 命令 | `core.test_platform`；`core.test_gap_content` | `reports/teaching-evaluation.json` | 已实现 |

### homework-review：作业提交与批改

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [HW-001](../openspec/changes/homework-review/specs/homework/spec.md) 文字与多附件版本提交 | `homework` | `assignment_views.submit`；`/api/assignments/<id>/submit/` | `core.test_homework`；`core.test_gap_content`（迁移 0008 回填）；`frontend/tests/homework.test.ts` | `reports/review-assignment-loading.md` | 已实现 |
| [HW-002](../openspec/changes/homework-review/specs/homework/spec.md) 教师批改与可控公开 | `homework` | `assignment_views.grade_submission`、`publish_grade`；`/api/submission-versions/<id>/(grade|publication)/` | `core.test_homework`；`core.test_gap_content`（学生 403 与审计） | — | 已实现 |
| [HW-003](../openspec/changes/homework-review/specs/homework/spec.md) 文件大窗预览与下载 | `homework` | `file_views.preview_file`、`FilePreview.vue`；`/api/files/<id>/preview/` | `core.test_homework` | — | 已实现 |
| [HW-004](../openspec/changes/homework-review/specs/homework/spec.md) 作业截止校验、截止状态与格式提示 | `homework` | `assignment_views`（创建校验、`is_past_due`、`is_closed`、`effective_extensions`、`extensions_restricted`）、`AssignmentWorkspace.vue` | `core.test_content_management`；`frontend/tests/assignmentClosed.test.ts` | — | 已实现 |
| [HW-005](../openspec/changes/homework-review/specs/homework/spec.md) 教师删除作业与课程资料 | `homework` | `content_service.delete_assignment`、`delete_material`；`DELETE /api/assignments/<id>/`、`DELETE /api/materials/<id>/`（只有接口，前端无按钮） | `core.test_content_management` | — | 已实现（已知小缺口：并发提交与删除作业可能外键错误，见 design Risks） |

### security-math：安全加固与数学展示

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [SM-004](../openspec/changes/security-math/specs/math-display/spec.md) 安全数学展示 | `math-display` | `frontend/src/mathMarkdown.ts`、`math.css` | `frontend/tests/mathMarkdown.test.ts` | — | 已实现 |
| [SM-001](../openspec/changes/security-math/specs/security-hardening/spec.md) 共享认证限流 | `security-hardening` | `auth_throttle.py` | `core.test_security_math` | — | 已实现 |
| [SM-002](../openspec/changes/security-math/specs/security-hardening/spec.md) 只读配置与成员隐私 | `security-hardening` | `platform_views`、`views.members`（教师可见邮箱） | `core.test_security_math` | — | 已实现 |
| [SM-003](../openspec/changes/security-math/specs/security-hardening/spec.md) 有界 MCP 响应 | `security-hardening` | `mcp_client.py` | `core.test_security_math`（`MCPBoundsTests`）；`core.test_gap_content`（`MCPTimeoutSelectionTests`） | — | 已实现 |

### exam-bank-agent：试卷识别与题库

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [EB-001](../openspec/changes/exam-bank-agent/specs/exam-bank/spec.md) 持久化上传识别与可回查来源 | `exam-bank` | `exam_service.py`、`exam_views.py`、`process_exam_sources` 命令；exam-worker | `core.test_exam_bank`、`core.test_gap_core.ExamUploadRejectionTests` | `reports/exam-bank-evidence.json`、`reports/review-exam-bank.md` | 已实现 |
| [EB-002](../openspec/changes/exam-bank-agent/specs/exam-bank/spec.md) 所有者管理与确认入库 | `exam-bank` | `exam_views.group_detail`、`source_detail` | `core.test_exam_bank`、`core.test_gap_core.ExamUploadRejectionTests` | `reports/review-exam-bank.md` | 已实现 |
| [EB-003](../openspec/changes/exam-bank-agent/specs/exam-bank/spec.md) 图文题组与固定组卷 | `exam-bank` | `exam_views.groups`、`quiz_models.ExamPaperEntry` | `core.test_exam_bank`；`frontend/tests/examWorkspace.test.ts` | `reports/review-exam-bank.md` | 已实现 |
| [EB-004](../openspec/changes/exam-bank-agent/specs/exam-bank/spec.md) 教师题库调用技能 | `exam-bank` | `exam_service` 题库工具（教师与所有者校验） | `core.test_exam_bank` | `reports/review-exam-bank.md` | 已实现 |
| [EB-005](../openspec/changes/exam-bank-agent/specs/exam-bank/spec.md) 逐题 AI 评阅建议 | `exam-bank` | `quiz_ai.py`、`useBatchQuizReview.ts` | `core.test_quiz_ai`、`core.test_exam_bank` | `reports/review-batch-quiz-review.md` | 已实现 |
| [EB-006](../openspec/changes/exam-bank-agent/specs/exam-bank/spec.md) 持续可编辑的原卷 | `exam-bank` | `exam_service`（可编辑原卷）、`ExamWorkspace.vue`、`PaperImageCropper.vue` | `core.test_exam_bank`；`frontend/tests/examWorkspace.test.ts`、`paperImageCropper.test.ts` | `reports/review-editable-paper.md`、`reports/review-crop-preview.md` | 已实现 |

### ux-foundation：课程体验

| Requirement | capability | 实现位置 | 测试模块 | 证据报告 | 状态 |
| --- | --- | --- | --- | --- | --- |
| [UX-003](../openspec/changes/ux-foundation/specs/assessment-authoring/spec.md) 评分权重即时校验 | `assessment-authoring` | `GradebookWorkspace.vue`（权重校验）、`gradebook_service.validate_items` | `frontend/tests/gradebook.test.ts`；`core.test_gradebook` | `reports/review-ux-foundation.md` | 已实现 |
| [UX-004](../openspec/changes/ux-foundation/specs/assessment-authoring/spec.md) 组卷设分与草稿恢复 | `assessment-authoring` | `QuizWorkspace.vue`、`quiz_service`（随机规则设分） | `frontend/tests/quiz.test.ts`；`core.test_quiz` | `reports/review-02.md` | 已实现 |
| [UX-023](../openspec/changes/ux-foundation/specs/assessment-authoring/spec.md) 裁图预览与键盘微调 | `assessment-authoring` | `PaperImageCropper.vue` | `frontend/tests/paperImageCropper.test.ts` | `reports/review-crop-preview.md` | 已实现 |
| [UX-026](../openspec/changes/ux-foundation/specs/assessment-authoring/spec.md) 题库组合筛选 | `assessment-authoring` | `ExamWorkspace.vue`、`exam_views.py`（题库组合筛选） | `core.test_exam_bank`；`frontend/tests/examWorkspace.test.ts` | `reports/review-bank-filters.md` | 已实现 |
| [UX-001](../openspec/changes/ux-foundation/specs/course-shell/spec.md) 分层课程导航 | `course-shell` | `CourseNavigation.vue`、`router.ts` | `frontend/tests/courseNavigation.test.ts`、`routing.test.ts` | `reports/review-ux-routing.md`、`reports/review-ux-foundation.md` | 已实现 |
| [UX-002](../openspec/changes/ux-foundation/specs/course-shell/spec.md) 并发操作反馈与保存提示 | `course-shell` | `useToasts.ts`、`ToastStack.vue` | `frontend/tests/toasts.test.ts` | `reports/review-ux-foundation.md` | 已实现 |
| [UX-011](../openspec/changes/ux-foundation/specs/course-shell/spec.md) 加载占位与空状态区分 | `course-shell` | `WorkspaceSkeleton.vue`、`WorkspaceLoadError.vue` | `frontend/tests/workspaceSkeleton.test.ts` | `reports/review-ux-skeleton.md` | 已实现 |
| [UX-012](../openspec/changes/ux-foundation/specs/course-shell/spec.md) 工作区按需加载 | `course-shell` | `router.ts`、`asyncWorkspace.ts` | `frontend/tests/asyncWorkspace.test.ts` | `reports/review-ux-lazy-workspaces.md` | 已实现 |
| [UX-014](../openspec/changes/ux-foundation/specs/course-shell/spec.md) 稳定课程位置与浏览历史 | `course-shell` | `router.ts`、`CourseNavigation.vue` | `frontend/tests/routing.test.ts`、`courseNavigation.test.ts` | `reports/review-ux-routing.md` | 已实现 |
| [UX-024](../openspec/changes/ux-foundation/specs/course-shell/spec.md) 按角色呈现的课程首页 | `course-shell` | `CourseOverview.vue`、`dashboard_views.overview`；`/api/courses/<id>/overview/` | `core.test_dashboard`；`frontend/tests/courseOverview.test.ts` | `reports/review-course-overview.md` | 已实现 |
| [UX-005](../openspec/changes/ux-foundation/specs/forum-experience/spec.md) 论坛解决方案与公开回复搜索 | `forum-experience` | `ForumWorkspace.vue`、`forum_views.py`（解决方案、回复搜索） | `core.test_forum`；`frontend/tests/forum.test.ts` | `reports/review-ux-forum-discovery.md` | 已实现 |
| [UX-007](../openspec/changes/ux-foundation/specs/forum-experience/spec.md) 提问前相似讨论提示 | `forum-experience` | `ForumWorkspace.vue`、`forum_views.similar` | `core.test_forum`；`frontend/tests/forum.test.ts` | `reports/review-ux-forum-discovery.md` | 已实现 |
| [UX-008](../openspec/changes/ux-foundation/specs/forum-experience/spec.md) 论坛发现排序与发布者筛选 | `forum-experience` | `ForumWorkspace.vue` | `frontend/tests/forum.test.ts` | `reports/review-ux-forum-discovery.md` | 已实现 |
| [UX-009](../openspec/changes/ux-foundation/specs/forum-experience/spec.md) 论坛未发布内容恢复 | `forum-experience` | `ForumWorkspace.vue`（本地草稿恢复） | `frontend/tests/forum.test.ts` | `reports/review-ux-forum-drafts.md` | 已实现 |
| [UX-028](../openspec/changes/ux-foundation/specs/forum-experience/spec.md) 论坛帖子稳定地址 | `forum-experience` | `ForumWorkspace.vue`、`forum_views.py` | `core.test_forum`；`frontend/tests/forum.test.ts` | `reports/review-forum-links.md` | 已实现 |
| [UX-025](../openspec/changes/ux-foundation/specs/grade-notifications/spec.md) 持久成绩通知与已读状态 | `grade-notifications` | `notification_*`、`NotificationCenter.vue`；`/api/notifications/*` | `core.test_notifications`；`frontend/tests/notifications.test.ts` | `reports/review-grade-notifications.md` | 已实现 |
| [UX-017](../openspec/changes/ux-foundation/specs/grading-workspace/spec.md) 跨课程待批改入口 | `grading-workspace` | `GradingCenter.vue`、`assignment_views.grading_queue`；`/api/grading-queue/` | `core.test_homework`；`core.test_gap_content`（31 条分页）；`frontend/tests/gradingCenter.test.ts` | `reports/review-grading-center.md` | 已实现 |
| [UX-019](../openspec/changes/ux-foundation/specs/grading-workspace/spec.md) 批改草稿离开保护 | `grading-workspace` | `unsavedReviewNotes.ts`、`GradingCenter.vue` | `frontend/tests/gradingCenter.test.ts` | `reports/review-grading-center.md` | 已实现 |
| [UX-020](../openspec/changes/ux-foundation/specs/grading-workspace/spec.md) 测验按题对比批改 | `grading-workspace` | `QuestionComparison.vue`、`quiz_views.comparison` | `core.test_quiz`；`frontend/tests/questionComparison.test.ts` | `reports/review-question-comparison.md` | 已实现 |
| [UX-021](../openspec/changes/ux-foundation/specs/grading-workspace/spec.md) 本页批量 AI 评阅与逐题采用 | `grading-workspace` | `useBatchQuizReview.ts`、`quiz_ai.py` | `core.test_quiz_ai`；`frontend/tests/batchQuizReview.test.ts` | `reports/review-batch-quiz-review.md` | 已实现 |
| [UX-022](../openspec/changes/ux-foundation/specs/grading-workspace/spec.md) 按题工作台可恢复错误反馈 | `grading-workspace` | `RequestErrorPanel.vue` | `frontend/tests/apiError.test.ts` | `reports/review-request-error-panel.md` | 已实现 |
| [UX-010](../openspec/changes/ux-foundation/specs/learning-views/spec.md) 复习轮次进度与下一步 | `learning-views` | `ReviewProgress.vue` | `frontend/tests/reviewProgress.test.ts` | `reports/review-ux-review-progress.md` | 已实现 |
| [UX-013](../openspec/changes/ux-foundation/specs/learning-views/spec.md) 基于证据的个人学情概览 | `learning-views` | `LearningSummary.vue`、`learning_views.py` | `frontend/tests/learning-summary.test.ts`；`core.test_learning` | `reports/review-ux-learning-summary.md` | 已实现 |
| [UX-015](../openspec/changes/ux-foundation/specs/learning-views/spec.md) 错题复习入口 | `learning-views` | `WrongAnswerWorkspace.vue`、`coursework_views.wrong_answers` | `frontend/tests/wrongAnswers.test.ts`；`core.test_coursework` | `reports/review-ux-wrong-answers.md` | 已实现 |
| [UX-016](../openspec/changes/ux-foundation/specs/learning-views/spec.md) 私有错题自评与备注 | `learning-views` | `coursework_views.wrong_answer_reviews`、`WrongAnswerWorkspace.vue` | `core.test_coursework`；`core.test_gap_content`（备注 500 字）；`frontend/tests/wrongAnswers.test.ts` | `reports/review-wrong-answer-state.md` | 已实现 |

## 课程要求到 Requirement

| 课程要求 | Requirement |
| --- | --- |
| 登录与班级隔离 | FND-001、SEC-001 |
| 主路径一：讲义上传、切分建索引、本班检索带来源 | FND-002、AI-002 |
| 主路径二：助手配置与对话（提示词、技能、检索、工具、流式、记录） | FND-003、AI-001、AI-004 |
| 主路径三：作业发布、提交、批改、改分、错题、错题讲解 | FND-004、FND-005、HW-001 至 HW-005 |
| 五项 AI 能力：大模型、知识库与 RAG、智能体、技能、MCP | AI-001 至 AI-007、GRD-005 |
| 必做三技能：解题引导、作业批改、错题讲解 | AI-004、AI-007、FND-004 |
| 安全：权限、密钥、注入、XSS/CSRF、审计七列 | SEC-001 至 SEC-005、SM-001 至 SM-003 |
| 异步三判据（202、停消费者、重复投递） | FND-005 |
| 门禁（CI、分支保护、先红后绿）与容器交付 | DLV-003、DLV-004、BASE-003 |
| 公网访问、检索性能对照与恢复演练 | DLV-001、DLV-002 |
| 观测：指标、图表、告警 | AI-006 |
| 扩展方向 E1 测验与题库 | QZ-001 至 QZ-008、EB-001 至 EB-006 |
| 扩展方向 E3 论坛 | FRM-001 至 FRM-004 |
| 扩展方向 E4 成绩册与学情 | GRD-001 至 GRD-005 |
| 扩展方向 E5 知识图谱与复习 | KNO-001 至 KNO-004 |

## ID 变更记录

Requirement ID 一经进入实现或验收记录不再复用；拆分与新增在此保留映射。

| ID | 变化 |
| --- | --- |
| FND-005 | 新增。从 FND-004 的"异步提交受理"场景中拆出，并补入停消费者、重复投递、P95 三判据 |
| AI-007 | 新增。从 AI-004 的"私有解题引导与真实检索"场景中拆出 |
| SEC-004 | 新增。从 DLV-002 的"固定 SQL、XSS 与 CSRF 反例"场景中拆出 |
| SEC-005 | 新增。统一错误体与外班不可探测：非成员一律 404，原先写“外班 403”的场景（SEC-001、FND-001、SM-002、FRM-001、UX-005 等）相应改为 404 |
| HW-004、HW-005 | 规约中已有，此前追踪表未列，现补齐 |
| DLV-001 | 改名为“公网访问与 HTTPS”；公网场景改为 Cloudflare 隧道（已完成），Caddy 生产 HTTPS 场景保留为备选 |
| DLV-004 | 删除“运行身份”场景与后端镜像多阶段、非 root 的 SHOULD 条款（代码未实现） |
| DLV-003、DLV-004 | 新增。CI 门禁与分支保护、容器交付，此前未写入规约 |
| QZ-008 | 此前规约中已有，但追踪表、proposal、tasks 只写到 QZ-007，现补齐 |
| INT-001 至 INT-003、PRE-001 至 PRE-003、NTF-001 至 NTF-003 | 删除。E2、E6、E7 本学期未实现，整个 `add-classroom-experience` change 已移除，ID 不再复用 |
| DLV-002 | 删除“已冻结指标的验证”“目标尚未冻结”两个场景（并发容量、响应目标、RPO/RTO 的冻结），Requirement 改名为“性能对照与恢复演练证据”，提交计数改为 202（任务受理）与重放 200 |
| SEC-003 | 补入审计七项信息（对应 `AuditEvent` 字段）与被拒请求同样记录的场景 |

## 维护规则

- 提交实现时在 PR 描述中引用 Requirement ID，并同步更新对应 `tasks.md` 的勾选与 `evidence:`；独立验收通过前不勾选验收类任务。
- 状态由代码与测试决定，不由文档描述决定；改变状态时同时给出测试模块或证据报告路径。
- 新增或拆分 Requirement 时在上节登记；共同模块在实现开始前指定单项主责与独立验收人，见 [团队分工](team.md)。
- 追加或修改本表后运行 `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive`，并核对每个 ID 仍能在 spec 中找到。
