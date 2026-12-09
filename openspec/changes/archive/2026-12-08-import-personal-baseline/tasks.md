> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成。标“组员陈述”的验收项只有口头结论，没有原始记录，不等同于可复查的运行证据。

## 1. 来源与启动

- [x] 1.1 BASE-001 记录导入源码的完整提交号与技术栈。
  - verify: `grep -n 5fb4aa7af535e5b0be463e8c4e4ad4584098c2af docs/history/baseline-v0.1.0.md`
  - evidence: docs/history/baseline-v0.1.0.md
- [x] 1.2 BASE-001 随机配置脚本、Compose 启动与就绪检查。
  - verify: `python scripts/setup_local.py && docker compose up -d --wait && curl -fsS http://localhost:5174/health/`
  - evidence: reports/boot-reproduce.md（2026-11-04 本机运行记录）
- [x] 1.3 BASE-001 已有 `.env` 时 `setup_local.py` 不覆盖（在临时目录副本中运行，不动真实 `.env`）；缺失时创建 0600 文件与随机密钥且不打印。
  - verify: `python3 -m unittest discover -s scripts/tests -p test_setup_local.py`
  - evidence: scripts/tests/test_setup_local.py
- [x] 1.4 BASE-001 验收夹具：显式选择、强密码、空库、并发只导入一套、失败回滚。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_acceptance_seed`
  - evidence: backend/core/test_acceptance_seed.py
- [x] 1.5 BASE-001 就绪检查在数据库不可达时返回 503 且不泄露异常。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.RequestBoundaryTests.test_readiness_detects_database_outage`
  - evidence: backend/core/test_baseline_security.py
- [x] 1.6 BASE-001 另一位成员按 README 在自己的机器上从空目录冷启动。
  - verify: `docker compose up -d --wait && curl -fsS http://localhost:5174/health/`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md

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
- [x] 2.4 BASE-002 检索参数含 NUL 字符时 keyword 与 hybrid 模式均返回 400。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_baseline_security.RequestBoundaryTests.test_search_rejects_nul_character_instead_of_server_error`
  - evidence: backend/core/test_baseline_security.py

## 3. 演示模式讲义检索

- [x] 3.1 BASE-004 无嵌入服务的 mock 模式下讲义索引成功，向量确定、归一化，真实提供方缺嵌入服务仍失败。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_mock_embedding.MockEmbeddingTests core.test_mock_embedding.MockModeIndexingTests.test_lecture_indexes_without_an_embedding_service`
  - evidence: backend/core/test_mock_embedding.py
- [x] 3.2 BASE-004 短中文查询子串兜底并带来源，未命中不编造，`%` 与 `_` 按字面匹配。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_mock_embedding.MockModeIndexingTests.test_short_chinese_query_hits_the_chunk_with_a_source core.test_mock_embedding.MockModeIndexingTests.test_miss_is_reported_not_invented core.test_mock_embedding.MockModeIndexingTests.test_percent_and_underscore_are_literal_in_substring_fallback`
  - evidence: backend/core/test_mock_embedding.py
- [x] 3.3 BASE-004 嵌入服务不可用时 hybrid 降级为关键字，vector 模式仍报错。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_mock_embedding.MockModeIndexingTests.test_hybrid_degrades_to_keyword_when_embedding_service_is_down`
  - evidence: backend/core/test_mock_embedding.py

## 4. 检查与交付冒烟

- [x] 4.1 BASE-003 统一功能检查入口，失败即停止。
  - verify: `python scripts/check.py`
  - evidence: reports/gate-red-green.md（原源码红、新源码绿）
- [x] 4.2 BASE-003 安全检查：密钥扫描与依赖审计。
  - verify: `python scripts/check.py --security`
  - evidence: reports/gate-red-green.md、reports/security-baseline.md
- [x] 4.3 BASE-003 冒烟脚本前置条件：必须显式保留夹具、证据文件不覆盖、真实模型被拒、凭据只走标准输入。
  - verify: `python -m unittest discover -s scripts/tests -p test_smoke.py`
  - evidence: scripts/tests/test_smoke.py
- [x] 4.4 BASE-003 当前版本交付冒烟（登录、权限、SSE、MCP 先待确认后执行）。
  - verify: `python scripts/smoke.py --sandbox --retain-fixtures --output /tmp/smoke-check.json`
  - evidence: reports/ci-smoke.md（2026-11-16 独立 mock 环境运行记录）

## 5. 门禁与提交

- [x] 5.1 基础版分支与 PR #1 已提交。
  - verify: `gh pr view 1 --json state,mergedAt`
  - evidence: reports/pipeline.md
- [x] 5.2 BASE-003 `baseline.yml` 在 GitHub 上成功运行一次。
  - verify: `gh run view 48109377132 --json conclusion --jq .conclusion` 与 `gh run view 48121260951 --json conclusion --jq .conclusion`（期望均输出 `success`）
  - evidence: GitHub Actions 运行 #36，PR #10 触发，Success，用时 8 分 13 秒，https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48109377132 ；2026-12-09 补记：`main` 上的 push 运行 #39（提交 `2972898`，Success，7 分 16 秒）https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48121260951 ，另有 #37、#38 也为 Success。转移前 35 次运行因账号账单锁定失败，见 reports/pipeline.md。与 `establish-course-foundation` 的任务 4.7 为同一件事
- [x] 5.3 main 分支保护启用并要求 CI 检查通过。与 DLV-003 任务 4.8 为同一件事，在 `establish-course-foundation` 处理。
  - verify: `gh api repos/{owner}/{repo}/branches/main/protection --jq .required_status_checks.contexts`（该命令未在仓库记录中执行）
  - evidence: 仓库所有者于 2026-12-09 确认已启用，按所有者陈述勾选；规则项未核对，规则页截图未入库，“CI 拦截合入”仍没有演示记录。详见 `establish-course-foundation` 任务 4.8

## 6. 校验与归档

- [x] 6.1 `openspec validate import-personal-baseline --strict` 通过。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate import-personal-baseline --strict --no-interactive`
  - evidence: 2026-12-08 本地运行，退出码 0（命令输出 `Change 'import-personal-baseline' is valid`）
- [x] 6.2 归档（`openspec archive`）。前置的补测试（1.3）已完成；5.3（main 分支保护）当时未完成，带着这一项归档（2026-12-09 已按所有者陈述勾选）。2026-12-08 由仓库所有者决定并执行，8 个 change 一并归档。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive import-personal-baseline -y && ls openspec/specs/baseline-delivery/spec.md`
  - evidence: openspec/changes/archive/2026-12-08-import-personal-baseline/，生成 openspec/specs/baseline-delivery/spec.md；`openspec validate --all --strict --no-interactive` 通过（19 项）

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| BASE-001 | 1.1 1.2 1.3 1.4 1.5 1.6 |
| BASE-002 | 2.1 2.2 2.3 2.4 |
| BASE-003 | 4.1 4.2 4.3 4.4 5.2 |
| BASE-004 | 3.1 3.2 3.3 |
