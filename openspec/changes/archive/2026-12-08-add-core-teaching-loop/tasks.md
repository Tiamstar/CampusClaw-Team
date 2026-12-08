# 任务清单

勾选规则：`[x]` 表示仓库里有对应的测试文件或证据报告（行尾 `evidence:`）；队友交叉验收没有当时的书面记录，按组员陈述（2026-12-08）勾选，见 [reports/acceptance-independent-rerun.md](../../../../reports/acceptance-independent-rerun.md)；缺测试或依赖外部资源的任务保持 `[ ]` 并写明原因。后端测试前先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。

## 1. E1 测验与题库（quiz）

- [x] 1.1 QZ-001 五类题与知识点题库：非法题目 400、学生访问题库 403、手写图片授权
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput`
  - verify: `cd frontend && npm test -- tests/quiz.test.ts`
  - evidence: backend/core/test_quiz.py, frontend/tests/quiz.test.ts
- [x] 1.2 QZ-002 随机组卷与快照：题库修改不影响快照、题量不足 400、随机规则设分
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput`
  - evidence: backend/core/test_quiz.py, reports/review-02.md
- [x] 1.3 QZ-002 补测试：开放前、关闭后、次数用尽开考返回 409（代码已有判断，`test_quiz` 无对应用例）；用例另覆盖已关闭状态 409、教师开考 403，且 409 后无答卷残留
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.QuizOpenWindowTests --noinput`
  - evidence: backend/core/test_gap_core.py
- [x] 1.4 QZ-003 版本化保存：刷新恢复、旧版本/同键异内容/过期均 409
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput`
  - verify: `cd frontend && npm test -- tests/quizAttempt.test.ts`
  - evidence: backend/core/test_quiz.py, frontend/tests/quizAttempt.test.ts
- [x] 1.5 QZ-004 幂等交卷与服务端截止：并发开考与并发交卷、到点自动交卷、关闭测验
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput`
  - evidence: backend/core/test_quiz.py, reports/risk-concurrency.md
- [x] 1.6 QZ-005 确定性评分与复核：五类题规则、复核权限与过期版本、AI 建议只对教师可见、失败不写分
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz core.test_quiz_ai --noinput`
  - verify: `cd frontend && npm test -- tests/batchQuizReview.test.ts tests/questionComparison.test.ts`
  - evidence: backend/core/test_quiz_ai.py, reports/review-batch-quiz-review.md
- [x] 1.7 QZ-006 发布与可见性：待复核时发布 409、公布时间前不含答案、他人答卷 403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput`
  - evidence: backend/core/test_quiz.py
- [x] 1.8 QZ-007 题目统计：8 人固定夹具、小样本为 null、学生 403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput`
  - evidence: backend/core/test_quiz.py
- [x] 1.9 QZ-008 批量导入：XLSX/DOCX 往返、错误行整批阻止、幂等回执、不受支持内容、学生 403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_question_import --noinput`
  - evidence: backend/core/test_question_import.py, reports/mvp-completion-audit-20261116.md

## 2. E3 论坛（forum）

- [x] 2.1 FRM-001 匿名与治理：同学只见"匿名同学"、教师见真实作者、越权 403/400
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_forum --noinput`
  - verify: `cd frontend && npm test -- tests/forum.test.ts`
  - evidence: backend/core/test_forum.py, frontend/tests/forum.test.ts
- [x] 2.2 FRM-002 相似帖：只在本班检索、失败降级仍可发帖
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_forum --noinput`
  - evidence: backend/core/test_forum.py
- [x] 2.3 FRM-003 答疑草稿：停用 409、无依据不调模型、教师确认发布 201/200、来源变化 409、失败分类
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_forum --noinput`
  - evidence: backend/core/test_forum.py, reports/forum-diagnostics.md, reports/x02.md
- [x] 2.4 FRM-004 未答复提醒：扫描去重、答复后关闭、学生 403、单项扫描失败不影响其他
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_forum core.test_scheduled_tasks --noinput`
  - evidence: backend/core/test_forum.py, backend/core/test_scheduled_tasks.py, reports/review-01.md

## 3. E4 成绩册与学情（gradebook）

- [x] 3.1 GRD-001 成绩汇总：77.00 例、非法策略、缺分与待复核、来源变化使快照失效、满分变化
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_gradebook --noinput`
  - verify: `cd frontend && npm test -- tests/gradebook.test.ts`
  - evidence: backend/core/test_gradebook.py, reports/x01.md
- [x] 3.2 GRD-002 发布与 Excel 导出：无公式节点、学生 403、学生只读自己的行
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_gradebook --noinput`
  - evidence: backend/core/test_gradebook.py
- [x] 3.3 GRD-003 学情口径：未知不记零、未发布旁路 403、窗口与时区、非法输入 400
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_learning --noinput`
  - verify: `cd frontend && npm test -- tests/learning.test.ts tests/learning-summary.test.ts`
  - evidence: backend/core/test_learning.py
- [x] 3.4 GRD-004 诊断报告：复核发布、同哈希 HTML/PDF、撤回、无证据不调模型、迟到/停用/撤权、不泄露答案键
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_diagnostic --noinput`
  - verify: `cd frontend && npm test -- tests/diagnostic.test.ts`
  - evidence: backend/core/test_diagnostic.py
- [x] 3.5 GRD-005 只读 MCP 数据工具：三工具与页面一致、缺令牌 401、越权与未开放字段被拒、通知不执行
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_data_mcp --noinput`
  - evidence: backend/core/test_data_mcp.py

## 4. E5 知识图谱与复习（knowledge）

- [x] 4.1 KNO-001 抽取与校对：批准写入、环与来源失效 409、停用/失败/无依据/取消、学生 403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_graph --noinput`
  - verify: `cd frontend && npm test -- tests/graph.test.ts`
  - evidence: backend/core/test_graph.py
- [x] 4.2 KNO-002 稳定知识点与关联：重命名/停用保留 ID、跨课程 400/403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_graph --noinput`
  - evidence: backend/core/test_graph.py
- [x] 4.3 KNO-003 掌握度与图谱一致：与学情逐字段相同、他人视图 403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_graph core.test_learning --noinput`
  - evidence: backend/core/test_graph.py
- [x] 4.4 KNO-004 复习路径与提醒：先修顺序、模型越界、确认/重排/取消、依据变化、夏令时校验、他人 403
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_review --noinput`
  - verify: `cd frontend && npm test -- tests/review.test.ts tests/reviewProgress.test.ts`
  - evidence: backend/core/test_review.py

## 5. 联调与交叉验收

- [x] 5.1 联调测验、正式评分、成绩册、掌握度、复习路径（实现者本机，合成学生，记录已保留）
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_x01_command core.test_x02_command --noinput`
  - evidence: reports/x01.md, reports/x02.md, reports/retained-chain.md
- [x] 5.2 注入并发保存、重复交卷、晚到任务、模型失败、权限攻击和数据缺失，整理为一份负例清单并逐项复跑
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.QuizConcurrentSaveTests core.test_gap_core.QuizNegativeSequentialTests core.test_gap_core.AssistantModelFailureTests core.test_gap_core.CrossCourseInjectionTests core.test_course_assistant core.test_sec08 --noinput`；完整清单与逐项命令见 reports/negative-cases.md
  - evidence: reports/negative-cases.md, backend/core/test_gap_core.py
- [x] 5.3 陈志康独立验收 E1/E4（QZ、GRD），李非凡独立验收 E3/E5（FRM、KNO），按 docs/acceptance.md 执行
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && make check`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md
- [x] 5.4 公网复验与证据脱敏：经 Cloudflare 隧道地址从公网走通登录、检索、提交与外班 404；演示账号凭据不入库
  - verify: `make tunnel` 后 `curl -fsS https://<打印出的地址>/health/`
  - evidence: reports/public-deployment.md；依赖 [establish-course-foundation](../2026-12-08-establish-course-foundation/tasks.md) 的 4.2

## 6. 规约校验

- [x] 6.1 `openspec validate add-core-teaching-loop --strict` 退出 0
  - evidence: 本地执行退出码 0；CI 步骤见 .github/workflows/baseline.yml
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate add-core-teaching-loop --strict --no-interactive`

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| QZ-001 | 1.1 |
| QZ-002 | 1.2, 1.3 |
| QZ-003 | 1.4 |
| QZ-004 | 1.5 |
| QZ-005 | 1.6 |
| QZ-006 | 1.7 |
| QZ-007 | 1.8 |
| QZ-008 | 1.9 |
| FRM-001 | 2.1 |
| FRM-002 | 2.2 |
| FRM-003 | 2.3 |
| FRM-004 | 2.4 |
| GRD-001 | 3.1, 5.1 |
| GRD-002 | 3.2 |
| GRD-003 | 3.3 |
| GRD-004 | 3.4 |
| GRD-005 | 3.5 |
| KNO-001 | 4.1 |
| KNO-002 | 4.2 |
| KNO-003 | 4.3, 5.1 |
| KNO-004 | 4.4, 5.1 |
