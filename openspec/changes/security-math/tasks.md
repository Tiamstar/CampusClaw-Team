> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成或待队友验收。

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
- [ ] 2.3 SM-002 补测试：非课程成员读取成员列表返回 403。原因：`views.members` 有该分支，无对应用例。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math`（用例待新增）

## 3. MCP 有界响应

- [x] 3.1 SM-003 超长行、累计超限、持续事件被拒；分块 UTF-8、CRLF 与 JSON 正常解析。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.MCPBoundsTests`
  - evidence: backend/core/test_security_math.py
- [ ] 3.2 SM-003 补测试：`tools/call` 使用 55 秒时限、其他 RPC 使用 15 秒。原因：现有用例只覆盖 `RPC_TIMEOUT` 被改小后的行为，未断言两个常量的取值与选择。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math.MCPBoundsTests`（用例待新增）

## 4. 数学展示（math-display）

- [x] 4.1 SM-004 五种公式写法渲染、代码与货币保持原文、流式未闭合降级、错误公式与恶意输入安全。
  - verify: `cd frontend && npm test -- tests/mathMarkdown.test.ts`
  - evidence: frontend/tests/mathMarkdown.test.ts
- [ ] 4.2 SM-004 补验证：窄屏下长块级公式在自身区域横向滚动。原因：仅有 CSS 规则（`frontend/src/math.css` 的 `.katex-display { overflow-x: auto }`），没有视口测试或截图记录。
  - verify: `grep -n "overflow-x: auto" frontend/src/math.css`（仅验证规则存在；视口验证待补）

## 5. 校验与验收

- [ ] 5.1 另一名成员独立复核本 change 并登记结果。待队友验收。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_security_math`
- [ ] 5.2 `openspec validate security-math --strict` 通过。归档前再执行一次。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate security-math --strict --no-interactive`
- [ ] 5.3 5.1 完成后归档。待队友验收。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive security-math -y && ls openspec/specs/security-hardening/spec.md openspec/specs/math-display/spec.md`

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| SM-001 | 1.1 1.2 1.3 1.4 |
| SM-002 | 2.1 2.2 2.3 |
| SM-003 | 3.1 3.2 |
| SM-004 | 4.1 4.2 |
