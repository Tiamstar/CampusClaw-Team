> 约定：后端测试命令均需先执行 `python scripts/setup_local.py && docker compose up -d --wait db`。`[x]` 表示仓库内存在对应测试或运行记录；`[ ]` 表示未完成。标“组员陈述”的验收项只有口头结论，没有原始记录，不等同于可复查的运行证据。

## 1. 目录与来源

- [x] 1.1 EDU-001 目录覆盖六个方向，改编技能带 40 位提交、MIT 许可与 `references/upstream.md`，目录接口不含正文与资源，退役技能详情 404。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform.PlatformTests.test_teaching_catalog_has_provenance_and_lazy_resources`
  - evidence: backend/core/test_platform.py；目录清单 backend/core/teaching_skills/catalog.json
- [x] 1.2 EDU-001 他人私有技能详情 404。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform.PlatformTests.test_catalog_upload_and_config_are_private`
  - evidence: backend/core/test_platform.py
- [x] 1.3 EDU-001 清点：13 项改编自 3 个上游仓库，另 5 项自建，共 18 项。
  - verify: `grep -c '"upstream"' backend/core/teaching_skills/catalog.json`（期望输出 13）
  - evidence: backend/core/teaching_skills/catalog.json；选型调研 docs/research/teaching-skills.md
- [x] 1.4 EDU-001 未登录或令牌无效访问 `GET /api/agent/catalog/` 返回 401。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.TeachingCatalogAuthTests --noinput`
  - evidence: backend/core/test_gap_content.py（`TeachingCatalogAuthTests`）

## 2. 应用推荐与绑定

- [x] 2.1 EDU-002 切换应用绑定推荐技能。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform.PlatformTests.test_application_selects_teaching_defaults_and_custom_upload_is_preserved`
  - evidence: backend/core/test_platform.py
- [x] 2.2 EDU-002 学生 403、非法类型 400、个人上传不可绑定、读取默认值不写库。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_course_assistant.CourseAssistantTests.test_read_defaults_no_writes_private_legacy_records_unchanged core.test_course_assistant.CourseAssistantTests.test_private_skills_servers_and_invalid_types_never_published`
  - evidence: backend/core/test_course_assistant.py
- [x] 2.3 EDU-002 并发写入只有一个版本成功，过期版本 409。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_course_assistant.CourseAssistantTests.test_parallel_writes_one_revision_wins`
  - evidence: backend/core/test_course_assistant.py
- [x] 2.4 EDU-002 历史绑定读取时映射且不改写。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform.PlatformTests.test_legacy_bindings_resolve_without_get_overwriting_preferences`
  - evidence: backend/core/test_platform.py
- [x] 2.5 EDU-002 保存失败时界面恢复原选择且不触发对话；学生只读。
  - verify: `cd frontend && npm test -- tests/teachingStudio.test.ts`
  - evidence: frontend/tests/teachingStudio.test.ts
- [x] 2.6 EDU-002 请求不含 `use_knowledge` 时保持原值（后端）；非布尔值返回 400 且原值不变。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.AssistantConfigKnowledgeTests --noinput`
  - evidence: backend/core/test_gap_content.py（`AssistantConfigKnowledgeTests`）

## 3. 脚本工具与真实服务验证

- [x] 3.1 EDU-003 纯提示技能不声明 `run_skill_script`。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform.PlatformTests.test_prompt_only_teaching_skill_does_not_offer_script_execution`
  - evidence: backend/core/test_platform.py
- [x] 3.2 EDU-003 绑定含脚本技能时声明 `run_skill_script`，非 `scripts/` 路径、未列出脚本、未绑定技能的调用返回错误且不访问沙箱。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.BoundScriptSkillTests --noinput`
  - evidence: backend/core/test_gap_content.py（`BoundScriptSkillTests`）
- [x] 3.3 EDU-003 mock 运行在轨迹中标记 `sent: false`。
  - verify: `docker compose run --rm --no-deps backend python manage.py test core.test_platform.PlatformTests.test_mock_trace_explicitly_marks_no_external_request`
  - evidence: backend/core/test_platform.py
- [x] 3.4 EDU-003 真实模型四个合成教学场景（备课、逐步引导、错因诊断、学习数据脚本统计）。
  - verify: `docker compose exec -T backend python manage.py verify_teaching_skills --real --output /tmp/teaching-evaluation.json`（需配置真实模型）
  - evidence: reports/teaching-evaluation.json、reports/teaching-update.md
- [x] 3.5 EDU-003 `verify_teaching_skills` 缺少 `--real` 或 provider 为 mock 时拒绝执行（`CommandError`），且不创建用户或课程。
  - verify: `docker compose run --rm --no-deps -e POSTGRES_DB=campus_t2 -v "$PWD/backend/core:/app/core:ro" -v "$PWD/backend/campus:/app/campus:ro" backend python manage.py test core.test_gap_content.VerifyTeachingSkillsGuardTests --noinput`
  - evidence: backend/core/test_gap_content.py（`VerifyTeachingSkillsGuardTests`）

## 4. 校验与验收

- [x] 4.1 团队成员在真实教学场景使用并交叉评审。
  - verify: `docker compose exec -T backend python manage.py verify_teaching_skills --real`
  - evidence: 组员陈述（2026-12-08），无原始记录，见 reports/acceptance-independent-rerun.md
- [x] 4.2 `openspec validate teaching-skill-catalog --strict` 通过。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate teaching-skill-catalog --strict --no-interactive`
  - evidence: 2026-12-08 本地运行，退出码 0（命令输出 `Change 'teaching-skill-catalog' is valid`）
- [x] 4.3 归档（`openspec archive`）。前置的补测试（1.4、2.6、3.2、3.5）已完成；2026-12-08 由仓库所有者决定并执行，8 个 change 一并归档。
  - verify: `npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive teaching-skill-catalog -y && ls openspec/specs/teaching-catalog/spec.md`
  - evidence: openspec/changes/archive/2026-12-08-teaching-skill-catalog/，生成 openspec/specs/teaching-catalog/spec.md；`openspec validate --all --strict --no-interactive` 通过（19 项）

## 需求—任务覆盖表

| Requirement | 任务 |
| --- | --- |
| EDU-001 | 1.1 1.2 1.3 1.4 |
| EDU-002 | 2.1 2.2 2.3 2.4 2.5 2.6 4.1 |
| EDU-003 | 3.1 3.2 3.3 3.4 3.5 |
