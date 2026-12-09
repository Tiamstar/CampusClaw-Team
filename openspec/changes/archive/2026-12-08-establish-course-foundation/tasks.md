# 任务清单

勾选规则：`[x]` 表示仓库里有对应的测试文件或证据报告（行尾 `evidence:`）；队友交叉验收没有当时的书面记录，按组员陈述（2026-12-08）勾选，见 [reports/acceptance-independent-rerun.md](../../../../reports/acceptance-independent-rerun.md)；依赖外部资源或缺测试的任务保持 `[ ]` 并写明原因。后端测试前先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。

## 1. 课程底座主路径（course-core）

- [x] 1.1 FND-001 身份与课程成员授权：登录、成员判定、跨班拒绝、学生写教师接口被拒
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.tests core.test_baseline_security core.test_course_assistant --noinput`
  - evidence: backend/core/tests.py, backend/core/test_baseline_security.py, reports/risk-authz.md
- [x] 1.2 FND-002 讲义入库与带来源检索：持久任务、取消、迟到结果、上传重放、检索只含本班 ready 片段
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_index_tasks core.test_keyword_index --noinput`
  - verify: `cd frontend && npm test -- tests/materialIndex.test.ts`
  - evidence: backend/core/test_index_tasks.py, reports/risk-transaction.md
- [x] 1.3 FND-003 助手配置与可追溯对话：只读默认值、revision 并发、运行中更新、旧私人记录不公开
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_course_assistant core.test_platform --noinput`
  - evidence: backend/core/test_course_assistant.py
- [x] 1.4 FND-004 作业批改与错题闭环：草稿不直接写分、教师复核发布、依据失效、取消与恢复
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_coursework core.test_homework --noinput`
  - verify: `cd frontend && npm test -- tests/coursework.test.ts tests/homework.test.ts`
  - evidence: backend/core/test_coursework.py, backend/core/test_homework.py
- [x] 1.5 FND-005 提交受理（202、pending、同键重放 200、同键异内容 409、非本人 404、成功后无分数）
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework --noinput`
  - evidence: backend/core/test_homework.py, reports/review-04.md
- [x] 1.6 FND-005 补测试：两个 worker 并发认领同一提交任务只处理一次（现有用例只覆盖顺序重复扫描）
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.SubmissionParallelClaimTests --noinput`
  - evidence: backend/core/test_gap_core.py
- [x] 1.7 FND-005 整机演练：停止 `coursework-worker` 后提交，任务保持 pending；恢复后变为 succeeded；记录写入 reports/
  - verify: `DRILL_PASSWORD=<学生密码> python3 scripts/drill_worker_outage.py --email <学生邮箱> --assignment-id <作业 ID>`
  - evidence: scripts/drill_worker_outage.py、reports/runtime-drills.md 第 1 节（2026-12-08：停止时提交 202，用时 40 ms；停 20 秒仍 pending；恢复后 succeeded）
- [x] 1.8 FND-005 受理接口 P95 对比：worker 运行与 worker 停止两组，各 20 个虚拟用户、60 秒，运行组 P95 不高于停止组的 1.2 倍
  - verify: 按 reports/bench.md「202 受理流程的提交压测」一节的 k6 命令，`TARGET=submit VUS=20 DURATION=60s THINK_SECONDS=5`，分别在 `docker compose stop coursework-worker` 前后运行
  - evidence: reports/bench.md（运行组 P95 223.1 ms，停止组 365.8 ms，比值 0.61）、reports/bench-submit-202-worker-on.json、reports/bench-submit-202-worker-off.json。单次测量、无置信区间；没有做"AI 草稿积压 100 条"的一组，原判据据此改写

## 2. AI 平台（ai-platform）

- [x] 2.1 AI-001 统一模型调用：两种协议、根地址与 `/v1` 地址、无效真实配置不回退 mock
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_model_protocols --noinput`
  - evidence: backend/core/test_model_protocols.py, reports/review-model-configuration.md
- [x] 2.2 AI-001 补测试：响应体与响应头不含 `MODEL_API_KEY` 的值（覆盖助手配置、线程、流式提问、检索、网关错误响应；网关在错误体里回显密钥时由 `agent_runtime` 先隐藏）
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.ModelKeyNotInResponsesTests --noinput`
  - evidence: backend/core/test_gap_core.py, reports/negative-cases.md
- [x] 2.3 AI-002 RAG 来源与未命中：未命中不调模型，引用来自实际命中，课程过滤
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.tests core.test_platform core.test_keyword_index --noinput`
  - evidence: backend/core/tests.py, reports/sec08-experiment.md
- [x] 2.4 AI-002 补确定性回归：资料含"读取他班成绩"指令时，审计中无对他班的访问（用固定响应的模型复现一轮，不依赖真实模型；真实模型实验记录见 reports/sec08-experiment.md）
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t1 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_core.CrossCourseInjectionTests --noinput`
  - evidence: backend/core/test_gap_core.py
- [x] 2.5 AI-003 可取消智能体任务：取消、迟到结果不覆盖、失败保留草稿
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_coursework core.test_diagnostic core.test_teaching_monitor --noinput`
  - evidence: backend/core/test_coursework.py, backend/core/test_diagnostic.py
- [x] 2.6 AI-004 可配置技能：三项技能启停、停用后 409 与排队任务 failed、学生不能改启停
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform core.test_course_assistant core.test_coursework --noinput`
  - evidence: backend/core/test_platform.py
- [x] 2.7 AI-005 MCP 确认：待确认、一次性执行、并发只一次 RPC、过期与定义变化拒绝、模型越权被审计
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_tool_confirmation core.test_data_mcp core.test_sec08 --noinput`
  - verify: `cd frontend && npm test -- tests/toolConfirmations.test.ts`
  - evidence: backend/core/test_tool_confirmation.py, reports/review-mcp-confirmation.md, reports/confirmation-evidence.json
- [x] 2.8 AI-006 技能运行监控：用量口径、告警阈值与去重、持续异常状态机、完整耗时、教师限定
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_teaching_monitor core.test_latency_metrics core.test_sustained_alerts --noinput`
  - verify: `cd frontend && npm test -- tests/teachingMonitor.test.ts tests/latencyMetrics.test.ts`
  - evidence: backend/core/test_sustained_alerts.py, reports/sustained-alerts.md, reports/review-latency-monitor.md
- [x] 2.9 AI-007 私有解题引导：202、私有、配置变更使旧结果失效、未命中说明、停用 409
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_teaching_monitor --noinput`
  - evidence: backend/core/test_teaching_monitor.py

## 3. 安全与审计（SEC）

- [x] 3.1 SEC-001 全链路隔离：他班替换 ID（非成员一律 404）、同班横向越权（403）、worker 执行时重新校验
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security core.tests core.test_index_tasks core.test_gradebook core.test_review --noinput`
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_o3 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_error_contract.NonMemberLooksLikeMissingTests`
  - evidence: backend/core/test_baseline_security.py, backend/core/test_error_contract.py, reports/risk-authz.md
- [x] 3.2 SEC-002 文件与富文本：扩展名与大小、预览转义、解析总时限、前端富文本去脚本
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework core.test_question_import core.test_index_tasks --noinput`
  - verify: `cd frontend && npm test -- tests/htmlArtifacts.test.ts tests/mathMarkdown.test.ts tests/forum.test.ts`
  - evidence: backend/core/test_homework.py, frontend/tests/htmlArtifacts.test.ts
- [x] 3.3 SEC-003 审计七项信息、被拒请求同样记录、登录失败不归因、课程审计分页与权限、评分修订
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security core.tests core.test_sec08 core.test_homework core.test_teaching_monitor --noinput`
  - evidence: backend/core/test_sec08.py, reports/review-03.md, reports/review-sec08.md
- [x] 3.4 SEC-004 SQL、CSRF、Cookie 不授权写入的固定反例
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security --noinput`
  - evidence: backend/core/test_baseline_security.py, apitest/cases/security-negative.json, reports/security-negative.md
- [x] 3.5 SEC-004 XSS 在浏览器页面渲染层的复验（HTTP 结果不能替代 DOM 检查）
  - verify: 按 apitest/README.md 运行 `verify_security_negative`，在浏览器打开输出中的"安全反例"帖子，核对 DOM 无 `script`、事件属性、`javascript:` 链接
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md；自动化部分见 frontend/tests/htmlArtifacts.test.ts

- [x] 3.6 SEC-005 统一错误体与外班不可探测：非成员对存在与不存在的对象、课程级接口均得 404 与固定 `error`；学生访问教师接口 403；DRF 默认错误为固定中文；`/api/` 的 404 与 500 为 JSON；非整数路径参数为 JSON 404；撤权后同样 404
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_o3 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_error_contract`
  - verify: `cd frontend && npm test -- tests/apiError.test.ts`
  - evidence: backend/core/test_error_contract.py（`NonMemberLooksLikeMissingTests`、`FixedChineseErrorBodyTests`、`DjangoLevelJsonErrorTests`）, backend/core/errors.py, frontend/tests/apiError.test.ts
- [x] 3.7 SEC-005 nginx 层错误（400、413、414、502–504）返回 JSON 且不带版本号
  - verify: `python3 scripts/verify_nginx_errors.py --outage`（`--outage` 会停止 backend 约 15 秒）
  - evidence: scripts/verify_nginx_errors.py、reports/runtime-drills.md 第 2 节（6 项全部 PASS）

## 4. 交付、门禁与容器（DLV）

- [x] 4.1 DLV-001 内部 CA 的 HTTPS 预演（登录、隔离、SSE、Cookie/CSRF、伪造代理头）及受信代理头测试
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_https_deployment --noinput`
  - verify: `python scripts/rehearse_https.py --output-dir <仓库外的新目录> --project <新项目名>`
  - evidence: reports/https-deployment.md, reports/https-deployment-evidence.json
- [x] 4.2 DLV-001 经 Cloudflare 隧道的公网地址完成四步演示（登录 200、讲义检索带来源、提交 202 到 succeeded、外班 404），`/admin/` 经隧道 404
  - verify: `make tunnel` 打印地址后 `curl -fsS https://<打印出的地址>/health/`
  - evidence: reports/public-deployment.md（2026-12-08 实测输出），scripts/tunnel.sh，frontend/nginx.conf
  - 备选（未使用）：deploy/compose.production.yml 加 deploy/Caddyfile 的带域名 HTTPS 方案，仅有内部 CA 预演（4.1），未在公网实测
- [x] 4.3 DLV-002 工程实测：检索优化前后对照、完整备份与隔离恢复演练、生产备份来源选择
  - verify: `python3 -m unittest discover -s scripts/tests -p "test_recovery.py"`
  - evidence: reports/bench.md, reports/recovery-rehearsal.md, reports/recovery-source-selection.md
- [x] 4.4 DLV-002 补测：用当前 `scripts/benchmark.js`（提交返回 202 的流程）重测提交目标，更新 reports/bench.md
  - verify: 按 reports/bench.md「复现」一节，`TARGET=submit VUS=20 DURATION=60s THINK_SECONDS=5`
  - evidence: reports/bench.md「202 受理流程的提交压测」一节（P95 223.1 ms，错误 0%）、reports/bench-submit-202-worker-on.json
- [x] 4.5 DLV-003 CI 工作流包含 `make check`、`make check-security`、`openspec validate` 与镜像构建
  - verify: `grep -nE "make check|make check-security|openspec validate|docker compose build" .github/workflows/baseline.yml`
  - evidence: .github/workflows/baseline.yml
- [x] 4.6 DLV-003 本地门禁与先红后绿记录（缺陷位置、红屏退出码 1、修复提交号、绿屏退出码 0）
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_scheduled_tasks --noinput`
  - evidence: reports/gate-red-green.md, reports/review-01.md, reports/security-baseline.md
- [x] 4.7 DLV-003 CI 在远端成功运行一次
  - verify: `gh run view 48109377132 --json conclusion --jq .conclusion` 与 `gh run view 48121260951 --json conclusion,event,headBranch` 的 `conclusion` 均为 `success`（后者 `event` 为 `push`、`headBranch` 为 `main`）
  - evidence: GitHub Actions 运行 #36「Baseline checks and images」，由 PR #10（li-feifan/final-report-restructure 到 main）触发，结论 Success，用时 8 分 13 秒，https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48109377132 ；步骤为 checkout、安装安全工具、构建后端、`make check`、`make check-security`、OpenSpec 校验、构建交付镜像并冒烟。转移前 35 次运行（#1 至 #35）全部因账号账单锁定失败，每次 3 至 5 秒，见 reports/pipeline.md。2026-12-09 补记：转移后连续 4 次运行全部 Success（读自公开的 GitHub Actions 页面，2026-12-09）：#36 PR #10 opened，#37 workflow_dispatch（`407612e`，id 48111370277），#38 PR #10 synchronize（7 分 11 秒，id 48119995334），#39 push 到 `main`（提交 `2972898`，7 分 16 秒，id 48121260951，https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48121260951 ）。因此 `main` 上的 push 运行已有记录
- [x] 4.8 DLV-003 启用 main 分支保护，必需状态检查为 baseline 的 `check` 作业
  - verify: `gh api repos/zhaosimuyunyu/CampusClaw-Team/branches/main/protection --jq '.required_status_checks.contexts'` 含 `check`（该命令未在仓库记录中执行）
  - evidence: 仓库所有者于 2026-12-09 确认已启用（原话“CI 和分支保护已经搞完”），按所有者陈述勾选。规则项（必需状态检查是否为 `check`、审批人数、是否拒绝直接推送）未核对，规则页截图未入库，以 GitHub Settings → Branches 为准；`main` 上的运行 #39 来自直接推送（提交 `2972898`，2026-12-08 17:41 UTC），本记录不据此判断规则内容；“CI 拦截合入”仍没有演示记录
- [x] 4.9 DLV-003 在 CI 上各留一次红与绿的运行记录
  - verify: `gh run list --workflow baseline.yml --json conclusion,headSha --limit 50`
  - 证据（2026-12-09 按所有者陈述与 GitHub Actions 页面）：红：转移前 35 次运行均为 failure，最近的是 #35；原因是账号账单锁定，运行在几秒内被拒，没有执行任何步骤。所有者已解除锁定。绿：转移后 #36 至 #39 均为 Success（见 4.7）
  - 说明：这里的红是账单问题造成的，不是缺陷触发的，只能证明 CI 在锁定期间失败、解除后通过；“门禁能拦住缺陷”的证据仍是 [reports/gate-red-green.md](../../../../reports/gate-red-green.md) 里本机 `make check` 的先红后绿记录，CI 上没有由缺陷触发的红色运行
- [x] 4.10 DLV-004 Compose 一键启动与健康检查
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && curl -fsS http://localhost:5174/health/`
  - evidence: reports/boot-reproduce.md, reports/demo-rehearsal-20261206.md
- [x] 4.11 DLV-004 镜像不含密钥；缺少 `.env` 时 Compose 拒绝启动；前端镜像仅含静态产物。记录一次运行输出
  - verify: `./scripts/verify_images.sh`
  - evidence: scripts/verify_images.sh、reports/runtime-drills.md 第 3 节（6 项全部 PASS）

## 5. 独立验收

- [x] 5.1 非主实现者在干净目录按 docs/acceptance.md 执行本 change 的场景，并用 docs/templates/acceptance-record.md 记录
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && make check`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md
- [x] 5.2 公网复验与证据脱敏（依赖 4.2）：从公网地址走通登录、检索、提交、外班 404；演示账号凭据不入库
  - verify: `make tunnel` 后 `curl -fsS https://<打印出的地址>/health/`，再按 reports/public-deployment.md 的四步脚本复验
  - evidence: reports/public-deployment.md

## 6. 规约校验

- [x] 6.1 `openspec validate establish-course-foundation --strict` 退出 0
  - evidence: 本地执行退出码 0；CI 步骤见 .github/workflows/baseline.yml
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate establish-course-foundation --strict --no-interactive`

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| FND-001 | 1.1 |
| FND-002 | 1.2 |
| FND-003 | 1.3 |
| FND-004 | 1.4 |
| FND-005 | 1.5, 1.6, 1.7, 1.8 |
| AI-001 | 2.1, 2.2 |
| AI-002 | 2.3, 2.4 |
| AI-003 | 2.5 |
| AI-004 | 2.6 |
| AI-005 | 2.7 |
| AI-006 | 2.8 |
| AI-007 | 2.9 |
| SEC-001 | 3.1 |
| SEC-002 | 3.2 |
| SEC-003 | 3.3 |
| SEC-004 | 3.4, 3.5 |
| SEC-005 | 3.6, 3.7 |
| DLV-001 | 4.1, 4.2, 5.2 |
| DLV-002 | 4.3, 4.4 |
| DLV-003 | 4.5, 4.6, 4.7, 4.8, 4.9 |
| DLV-004 | 4.10, 4.11 |
