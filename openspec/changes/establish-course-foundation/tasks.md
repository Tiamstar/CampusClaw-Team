# 任务清单

勾选规则：`[x]` 表示仓库里有对应的测试文件或证据报告（行尾 `evidence:`）；需要队友独立验收或依赖外部资源的任务保持 `[ ]` 并写明原因。后端测试前先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。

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
- [ ] 1.6 FND-005 补测试：两个 worker 并发认领同一提交任务只处理一次（现有用例只覆盖顺序重复扫描）
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_homework --noinput`
  - 原因：缺并发用例，需新增后勾选
- [ ] 1.7 FND-005 整机演练：停止 `coursework-worker` 后提交，任务保持 pending；恢复后变为 succeeded；记录写入 reports/
  - verify: `docker compose stop coursework-worker`，合成学生提交后 `curl -fsS -H "Authorization: Bearer $TOKEN" http://localhost:5174/api/submission-tasks/$TASK_ID/` 返回 `"status": "pending"`；`docker compose start coursework-worker` 后再次查询返回 `"status": "succeeded"`
  - 原因：现有证据（reports/review-04.md）只记录了正常运行时的 pending 到 succeeded，没有停机演练；待队友验收时一并执行
- [ ] 1.8 FND-005 受理接口 P95 对比：worker 停止与 AI 草稿积压不少于 100 条两组，各 20 个虚拟用户、60 秒，P95 之比不超过 1.2
  - verify: 按 reports/bench.md「复现」一节的 k6 命令，`TARGET=submit VUS=20 DURATION=60s THINK_SECONDS=5`，分别在两种 worker 状态下运行
  - 原因：现有 reports/bench.md 只测了固定 worker 状态下的提交 P95，没有对比组

## 2. AI 平台（ai-platform）

- [x] 2.1 AI-001 统一模型调用：两种协议、根地址与 `/v1` 地址、无效真实配置不回退 mock
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_model_protocols --noinput`
  - evidence: backend/core/test_model_protocols.py, reports/review-model-configuration.md
- [ ] 2.2 AI-001 补测试：响应体与响应头不含 `MODEL_API_KEY` 的值
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_course_assistant --noinput`
  - 原因：仓库扫描由 Gitleaks 覆盖，但没有针对 HTTP 响应的断言
- [x] 2.3 AI-002 RAG 来源与未命中：未命中不调模型，引用来自实际命中，课程过滤
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.tests core.test_platform core.test_keyword_index --noinput`
  - evidence: backend/core/tests.py, reports/sec08-experiment.md
- [ ] 2.4 AI-002 补确定性回归：资料含"读取他班成绩"指令时，审计中无对他班的访问（现有证据是真实模型实验记录，不可重复）
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_sec08 --noinput`
  - 原因：缺确定性用例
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

- [x] 3.1 SEC-001 全链路隔离：他班替换 ID、同班横向越权、worker 执行时重新校验
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security core.tests core.test_index_tasks core.test_gradebook core.test_review --noinput`
  - evidence: backend/core/test_baseline_security.py, reports/risk-authz.md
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
- [ ] 3.5 SEC-004 XSS 在浏览器页面渲染层的复验（HTTP 结果不能替代 DOM 检查）
  - verify: 按 apitest/README.md 运行 `verify_security_negative`，在浏览器打开输出中的"安全反例"帖子，核对 DOM 无 `script`、事件属性、`javascript:` 链接
  - 原因：待队友验收

## 4. 交付、门禁与容器（DLV）

- [x] 4.1 DLV-001 内部 CA 的 HTTPS 预演（登录、隔离、SSE、Cookie/CSRF、伪造代理头）及受信代理头测试
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_https_deployment --noinput`
  - verify: `python scripts/rehearse_https.py --output-dir <仓库外的新目录> --project <新项目名>`
  - evidence: reports/https-deployment.md, reports/https-deployment-evidence.json
- [ ] 4.2 DLV-001 公网 HTTPS 部署并完成教师/学生主路径
  - verify: `curl -fsSI https://<公网域名>/health/`
  - 原因：没有公网服务器与域名；全组需指定提供者与日期，见 docs/decisions.md
- [x] 4.3 DLV-002 工程实测：检索优化前后对照、容量探测、完整备份与隔离恢复演练、生产备份来源选择
  - verify: `python3 -m unittest discover -s scripts/tests -p "test_recovery.py"`
  - evidence: reports/bench.md, reports/recovery-rehearsal.md, reports/recovery-source-selection.md
- [ ] 4.4 DLV-002 冻结并发容量、响应目标、RPO/RTO 并写入仓库文档，再按目标复测
  - verify: `grep -nE "RPO|RTO" docs/deployment.md`
  - 原因：目标值未经全组确认，不能由单人填写
- [x] 4.5 DLV-003 CI 工作流包含 `make check`、`make check-security`、`openspec validate` 与镜像构建
  - verify: `grep -nE "make check|make check-security|openspec validate|docker compose build" .github/workflows/baseline.yml`
  - evidence: .github/workflows/baseline.yml
- [x] 4.6 DLV-003 本地门禁与先红后绿记录（缺陷位置、红屏退出码 1、修复提交号、绿屏退出码 0）
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_scheduled_tasks --noinput`
  - evidence: reports/gate-red-green.md, reports/review-01.md, reports/security-baseline.md
- [ ] 4.7 DLV-003 CI 在远端成功运行一次
  - verify: `gh run list --workflow baseline.yml --branch main --limit 1 --json conclusion --jq '.[0].conclusion'` 输出 `success`
  - 原因：远端三次运行均在步骤开始前被账号账单锁定阻断（见 reports/pipeline.md），需仓库所有者处理
- [ ] 4.8 DLV-003 启用 main 分支保护，必需状态检查为 baseline 的 `check` 作业
  - verify: `gh api repos/Tiamstar/CampusClaw-Team/branches/main/protection --jq '.required_status_checks.contexts'` 含 `check`
  - 原因：当前账号无 admin 权限，需仓库管理员操作
- [ ] 4.9 DLV-003 在 CI 上各留一次红与绿的运行记录
  - verify: `gh run list --workflow baseline.yml --json conclusion,headSha --limit 5`
  - 原因：依赖 4.7
- [x] 4.10 DLV-004 Compose 一键启动与健康检查
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && curl -fsS http://localhost:5174/health/`
  - evidence: reports/boot-reproduce.md, reports/demo-rehearsal-20261206.md
- [ ] 4.11 DLV-004 镜像不含密钥；缺少 `.env` 时 Compose 拒绝启动；前端镜像仅含静态产物。记录一次运行输出
  - verify: `! docker image inspect campusclaw-team-backend campusclaw-team-frontend --format '{{json .Config.Env}}' | grep -iE 'SECRET|PASSWORD|API_KEY|TOKEN'`
  - verify: `docker compose --env-file /dev/null config` 退出码非 0
  - 原因：规约已写，但仓库中没有这两条检查的运行记录
- [ ] 4.12 DLV-004 后端镜像改为多阶段构建并以非 root 用户运行（现为单阶段、root）
  - verify: `docker run --rm campusclaw-team-backend id -u` 输出不为 0
  - 原因：`backend/Dockerfile` 尚未改造

## 5. 独立验收

- [ ] 5.1 非主实现者在干净目录按 docs/acceptance.md 执行本 change 的场景，并用 docs/templates/acceptance-record.md 记录
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && make check`
  - 原因：待队友验收
- [ ] 5.2 公网复验与证据脱敏（依赖 4.2）
  - verify: `curl -fsS https://<公网域名>/health/`，再以教师与学生账号在公网地址走通 FND-002 至 FND-004 的主路径
  - 原因：依赖公网部署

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
| DLV-001 | 4.1, 4.2, 5.2 |
| DLV-002 | 4.3, 4.4 |
| DLV-003 | 4.5, 4.6, 4.7, 4.8, 4.9 |
| DLV-004 | 4.10, 4.11, 4.12 |
