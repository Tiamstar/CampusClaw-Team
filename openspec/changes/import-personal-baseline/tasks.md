> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成或待队友验收。

## 1. 来源与启动

- [x] 1.1 BASE-001 记录导入源码的完整提交号与技术栈。
  - verify: `grep -n 5fb4aa7af535e5b0be463e8c4e4ad4584098c2af docs/history/baseline-v0.1.0.md`
  - evidence: docs/history/baseline-v0.1.0.md
- [x] 1.2 BASE-001 随机配置脚本、Compose 启动与就绪检查。
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && curl -fsS http://localhost:5174/health/`
  - evidence: reports/boot-reproduce.md（2026-11-04 本机运行记录）
- [ ] 1.3 BASE-001 补测试：已有 `.env` 时 `setup_local.py` 不覆盖。原因：代码有该行为（输出 `Existing .env preserved.`），仓库无对应用例。
  - verify: `python -m unittest discover -s scripts/tests -p test_setup_local.py`（文件待新增）
- [x] 1.4 BASE-001 验收夹具：显式选择、强密码、空库、并发只导入一套、失败回滚。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_acceptance_seed`
  - evidence: backend/core/test_acceptance_seed.py
- [x] 1.5 BASE-001 就绪检查在数据库不可达时返回 503 且不泄露异常。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.RequestBoundaryTests.test_readiness_detects_database_outage`
  - evidence: backend/core/test_baseline_security.py
- [ ] 1.6 BASE-001 另一位成员按 README 在自己的机器上从空目录冷启动并登记结果。待队友验收。
  - verify: `docker compose up -d --wait && curl -fsS http://localhost:5174/health/`

## 2. 请求与工具授权边界

- [x] 2.1 BASE-002 非法 JSON 返回 400 且不创建线程；GET 重建索引返回 405。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.RequestBoundaryTests`
  - evidence: backend/core/test_baseline_security.py；修复前后对照 reports/security-fix-log.md
- [x] 2.2 BASE-002 成员资格撤回后工具执行被拒。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.ToolReauthorizationTests`
  - evidence: backend/core/test_baseline_security.py
- [x] 2.3 BASE-002 被拒请求与匿名请求写入审计，不含请求体。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.RequestBoundaryTests.test_denial_audit_has_actor_request_id_and_no_body core.test_baseline_security.RequestBoundaryTests.test_anonymous_request_is_denied_and_audited`
  - evidence: backend/core/test_baseline_security.py

## 3. 检查与交付冒烟

- [x] 3.1 BASE-003 统一功能检查入口，失败即停止。
  - verify: `python scripts/check.py`
  - evidence: reports/gate-red-green.md（原源码红、新源码绿）
- [x] 3.2 BASE-003 安全检查：密钥扫描与依赖审计。
  - verify: `python scripts/check.py --security`
  - evidence: reports/gate-red-green.md、reports/security-baseline.md
- [x] 3.3 BASE-003 冒烟脚本前置条件：必须显式保留夹具、证据文件不覆盖、真实模型被拒、凭据只走标准输入。
  - verify: `python -m unittest discover -s scripts/tests -p test_smoke.py`
  - evidence: scripts/tests/test_smoke.py
- [x] 3.4 BASE-003 当前版本交付冒烟（登录、权限、SSE、MCP 先待确认后执行）。
  - verify: `python scripts/smoke.py --sandbox --retain-fixtures --output /tmp/smoke-check.json`
  - evidence: reports/ci-smoke.md（2026-11-16 独立 mock 环境运行记录）

## 4. 门禁与提交

- [x] 4.1 基础版分支与 PR #1 已提交。
  - verify: `gh pr view 1 --json state,mergedAt`
  - evidence: reports/pipeline.md
- [ ] 4.2 BASE-003 `baseline.yml` 在 GitHub 上成功运行一次。原因：已有运行均因账号账单锁定未启动步骤，当前提交无成功运行，见 reports/pipeline.md。与 `establish-course-foundation` 的 DLV-003（CI 门禁与分支保护）任务 4.7 为同一件事，在那里统一处理。
  - verify: `gh run list --workflow baseline.yml --branch main --limit 1 --json conclusion --jq '.[0].conclusion'`（期望输出 `success`）
- [ ] 4.3 main 分支保护启用并要求 CI 检查通过。原因：仓库管理员尚未启用，当前账号无 admin 权限。与 DLV-003 任务 4.8 为同一件事，在 `establish-course-foundation` 处理。
  - verify: `gh api repos/{owner}/{repo}/branches/main/protection --jq .required_status_checks.contexts`

## 5. 校验与归档

- [ ] 5.1 `openspec validate import-personal-baseline --strict` 通过。归档前再执行一次。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate import-personal-baseline --strict --no-interactive`
- [ ] 5.2 队友验收 1.6 后执行归档。待队友验收。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive import-personal-baseline -y && ls openspec/specs/baseline-delivery/spec.md`

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| BASE-001 | 1.1 1.2 1.3 1.4 1.5 1.6 |
| BASE-002 | 2.1 2.2 2.3 |
| BASE-003 | 3.1 3.2 3.3 3.4 4.2 |
