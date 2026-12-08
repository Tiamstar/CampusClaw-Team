> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成。标“组员陈述”的验收项只有口头结论，没有原始记录，不等同于可复查的运行证据。

## 1. 认证限流（security-hardening）

- [x] 1.1 SM-001 邮箱额度跨 IP 共享、IP 额度跨邮箱共享并返回 `Retry-After`。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.AuthAndPrivacyTests.test_login_email_limit_spans_clients_and_ip_limit_spans_emails`
  - evidence: backend/core/test_security_math.py
- [x] 1.2 SM-001 验证码限流对已登录用户同样生效。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.AuthAndPrivacyTests.test_code_limit_also_applies_to_authenticated_user`
  - evidence: backend/core/test_security_math.py
- [x] 1.3 SM-001 计数只存 HMAC，窗口到期后恢复。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.AuthAndPrivacyTests.test_counters_expire_and_do_not_store_identity`
  - evidence: backend/core/test_security_math.py
- [x] 1.4 SM-001 并发 12 次请求在额度 3 下恰好 3 次通过。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.ConcurrentThrottleTests`
  - evidence: backend/core/test_security_math.py

## 2. 只读配置与成员隐私

- [x] 2.1 SM-002 GET 不建记录、学生 PUT 403、教师 PUT 持久化。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.AuthAndPrivacyTests.test_get_config_does_not_create_and_put_persists core.test_course_assistant.CourseAssistantTests.test_read_defaults_no_writes_private_legacy_records_unchanged`
  - evidence: backend/core/test_security_math.py、backend/core/test_course_assistant.py
- [x] 2.2 SM-002 仅教师在成员列表看到邮箱。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.AuthAndPrivacyTests.test_members_only_teacher_receives_email`
  - evidence: backend/core/test_security_math.py
- [x] 2.3 SM-002 非课程成员读取成员列表返回 404（与不存在的课程相同的固定响应）。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_o3 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_error_contract.NonMemberLooksLikeMissingTests.test_course_endpoints_are_404_for_existing_and_missing_courses`
  - evidence: backend/core/test_error_contract.py（`COURSE_ENDPOINTS` 含 `courses/{c}/members/`）

## 3. MCP 有界响应

- [x] 3.1 SM-003 超长行、累计超限、持续事件被拒；分块 UTF-8、CRLF 与 JSON 正常解析。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.MCPBoundsTests`
  - evidence: backend/core/test_security_math.py
- [x] 3.2 SM-003 `tools/call` 使用 55 秒时限、其他 RPC 使用 15 秒（断言两个常量与实际传入 `asyncio.timeout` 和 httpx 的取值，两个限时互不影响，不真实等待）。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.MCPTimeoutSelectionTests --noinput`
  - evidence: backend/core/test_gap_content.py（`MCPTimeoutSelectionTests`）

## 4. 数学展示（math-display）

- [x] 4.1 SM-004 五种公式写法渲染、代码与货币保持原文、流式未闭合降级、错误公式与恶意输入安全。
  - verify: `cd frontend && npm test -- tests/mathMarkdown.test.ts`
  - evidence: frontend/tests/mathMarkdown.test.ts
- [x] 4.2 SM-004 补验证：窄屏下长块级公式在自身区域横向滚动。原因：仅有 CSS 规则（`frontend/src/math.css` 的 `.katex-display { overflow-x: auto }`），没有视口测试或截图记录。
  - verify: `reports/ui/run-measure.sh`（一次性 `docker run --rm campusclaw-sandbox:local` 的无头 Chromium，375 px 宽 iframe）；规则守卫 `cd frontend && npm test -- tests/mathScroll.test.ts`
  - evidence: reports/ui/measure-output.txt 的 `math-375`（长块级公式 overflowX=auto，自身 clientWidth 343 / scrollWidth 1421，scrollLeft 可滚动，页面 scrollWidth=375 无横向滚动）与对照 `math-control-375`（去掉 math.css 后页面 scrollWidth 1578，出现整页横向滚动）、reports/ui/math-375.png、reports/ui/build-measure-pages.mjs、frontend/tests/mathScroll.test.ts。说明：公式用 katex 直接渲染并套真实 math.css 与 katex.min.css，不是完整应用页面

## 5. 校验与验收

- [x] 5.1 另一名成员独立复核本 change。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md
- [x] 5.2 `openspec validate security-math --strict` 通过。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate security-math --strict --no-interactive`
  - evidence: 2026-12-08 本地运行，退出码 0（命令输出 `Change 'security-math' is valid`）
- [x] 5.3 归档（`openspec archive`）。前置的补测试与验证（2.3、3.2、4.2）已完成；2026-12-08 由仓库所有者决定并执行，8 个 change 一并归档。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive security-math -y && ls openspec/specs/security-hardening/spec.md openspec/specs/math-display/spec.md`
  - evidence: openspec/changes/archive/2026-12-08-security-math/，生成 openspec/specs/security-hardening、math-display/spec.md；`openspec validate --all --strict --no-interactive` 通过（19 项）

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| SM-001 | 1.1 1.2 1.3 1.4 |
| SM-002 | 2.1 2.2 2.3 |
| SM-003 | 3.1 3.2 |
| SM-004 | 4.1 4.2 |
