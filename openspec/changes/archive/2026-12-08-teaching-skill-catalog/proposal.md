## Why

教师备课、出题、辅导和错题复习时，助手需要按教学场景选用技能，而不是面对一份通用开发技能目录；学生在课程助手里应只看到教师选定、可追溯来源的教学技能。个人项目原有 66 项通用技能（调试、部署、代码评审等）与教学无关，且没有来源与许可记录。

## What Changes

- 内置技能目录替换为 18 项教学技能：13 项按固定提交改编自 3 个 MIT 许可的公开仓库（保留来源提交、许可与上游原文），5 项为本项目自建（课程资料答疑、学习数据解读、学术阅读、试卷图文识别、教师题库检索）。清单以 `backend/core/teaching_skills/catalog.json` 为准。
- 技能按 6 个教学方向分类：备课设计、作业测评、个别辅导、错题复习、编程实验、资料研读。
- 9 个 AI 应用方向（`skill_catalog.py` 的 `APPS`）各自带推荐技能；教师切换应用时绑定对应技能。
- 旧技能 ID 通过 `LEGACY_SKILL_IDS` 映射到新 ID，读取时解析，不改写已保存配置。
- 只有技能目录里存在 `scripts/` 资源时才向模型提供 `run_skill_script` 工具。
- 常规自动测试使用 mock 模型，真实模型验证通过显式命令 `verify_teaching_skills --real` 执行，结果存入 `reports/teaching-evaluation.json`。

## Non-goals

- 不提供技能市场、在线安装或版本升级；上游更新需人工改编并重新固定提交。
- 个人上传技能保持私有，不能绑定到课程助手（课程助手配置对全班生效，见 `design.md`）。
- 不自动创建复习日程；`spaced-review` 只输出建议。
- 不在测试中调用真实模型或邮件服务。
- 不包含权限、评分与复习日程等业务能力，这些由 `establish-course-foundation` 与 `add-core-teaching-loop` 承担。
- 一次性环境操作（复制模型与 SMTP 本地配置、为失败资料重建索引）不属于本 change 的规约，记录见 `reports/teaching-update.md`。
- 本学期未实现，已移出：无（逐条对照代码后，EDU-001 至 EDU-003 的 Requirement 与 Scenario 均已实现，其中 4 个 Scenario 缺自动化测试，见 `tasks.md` 的“补测试”任务）。

## Capabilities

### New Capabilities

- `teaching-catalog`：教学技能目录、来源追溯、应用推荐与绑定、脚本工具与真实服务验证的边界。

### Modified Capabilities

无。课程助手配置的权限与版本控制在 `establish-course-foundation` 的 FND-003 定义，本 change 只增加应用与技能的对应关系。

## Impact

- 代码：`backend/core/skill_catalog.py`、`skill_runtime.py`、`platform_views.py`、`backend/core/teaching_skills/`（`catalog.json` 与各技能目录）、`frontend/src/AssistantStudio.vue`、`management/commands/verify_teaching_skills.py`。
- 接口：`GET /api/agent/catalog/`、`GET /api/agent/skills/{id}/`、`PUT /api/courses/{id}/assistant/`。
- 数据：无新增迁移；`CourseAssistantConfig.skill_ids` 保存新 ID，旧值保持原样。
- 文档：`docs/research/teaching-skills.md`（选型调研）、`docs/features/assistant-and-skills.md`。
- 风险：上游仓库的许可或内容变更不会自动同步；真实模型验证只覆盖 4 个合成场景。
