## Context

助手由课程级配置（`CourseAssistantConfig`，含应用、提示词、技能 ID 列表、MCP 引用、知识库开关与 `revision`）驱动，教师可改，全班共用。技能以目录中的 `SKILL.md` 为入口，运行时只向模型提供摘要，正文与资源由 `read_skill`、`read_skill_resource` 按需读取。

## Goals / Non-Goals

- 目标：EDU-001 至 EDU-003 可由 `core.test_platform`、`core.test_course_assistant` 与前端 `teachingStudio.test.ts` 判定。
- 非目标：见 `proposal.md` 的 Non-goals。

## Decisions

1. **技能目录放在仓库文件而不是数据库。** `catalog.json` 记录名称、方向、来源、版本、许可，`SKILL.md` 与 `references/`、`scripts/` 放在同名目录，启动时一次性加载。备选：存数据库由管理员维护。放弃原因：技能内容需随代码评审与固定提交，数据库编辑无法追溯。
2. **改编技能保留上游原文。** 13 项改编技能带完整 40 位 `upstream.commit`、`source_url` 含该提交、许可为 MIT，并在 `references/upstream.md` 保留上游原文；执行流程以中文适配版 `SKILL.md` 为准。备选：只保留链接。放弃原因：上游仓库可能改动或删除，无法复核当时依据。
3. **摘要与详情分离。** 目录接口不返回 `instructions`、`resources`、`binary_resources`；详情接口返回文本资源，二进制资源只返回名称。原因：目录在每次页面加载时请求，正文体积大且不应全部进入模型上下文。
4. **应用切换即绑定推荐技能，其余字段保持原值。** `PUT` 请求带 `app_id` 且与当前不同，且未显式给 `skill_ids` 时，技能取该应用的 `default_skill_ids`；`template`、`mcp_refs`、`use_knowledge` 未提供则保持原值。备选：切换应用只改应用 ID，技能由教师逐个添加。放弃原因：教师需要为每个应用重复挑选。
5. **课程助手只能绑定内置技能。** 配置对全班生效，个人上传技能含私有指令，绑定会向学生泄露；`skill_ids` 含非内置 ID 返回 400。服务端同时校验教师身份（学生 403）与 `revision`（过期 409），并在 `Course` 行锁内写入。备选：允许绑定并向学生展示上传技能。放弃原因：违反上传技能私有的约定。
6. **旧 ID 在读取时映射。** `LEGACY_SKILL_IDS` 把旧技能映射到新教学技能；没有替代项的旧内置技能（如 `codex-*`）被丢弃。GET 只返回解析结果，不写库；持久化只发生在教师显式 `PUT`。备选：用迁移批量改写。放弃原因：迁移不可逆地丢失旧值，且旧值可能仍被审计引用。
7. **脚本工具按资源存在才注册。** 已绑定技能的资源里有 `scripts/` 前缀才注册 `run_skill_script`，执行走独立 `sandbox-runner`（无网络、35 秒上限）。备选：始终注册，运行时再报错。放弃原因：模型会反复尝试调用不存在的脚本。
8. **真实模型验证与常规测试分离。** 测试环境强制清空 `MODEL_API_KEY` 等变量并使用 `MODEL_PROVIDER=mock`；mock 运行在审计轨迹中标记 `sent: false`、`endpoint: null`。`verify_teaching_skills --real` 在 provider 为 mock 时拒绝执行，使用一次性账号与合成题目，结束后清理。

班级隔离：技能目录不含课程数据；课程助手配置按课程 ID 读取，访问前先校验 `Membership`，非成员返回 404，GET 与按 ID 的 PUT 都经过同一校验。

## Risks / Trade-offs

- 改编技能的中文适配版与上游可能分歧，上游更新不会自动同步。
- 真实模型验证只覆盖 4 个合成场景，不代表所有技能的输出质量。
- 目录启动时全量读入内存，技能数量增加到数百项时需改为懒加载。

## Migration Plan

无迁移。回滚方式：恢复上一版 `catalog.json` 与技能目录；已保存的新 ID 会在读取时被过滤（不在目录中的内置 ID 被忽略），需教师重新选择。

## Open Questions

- 教师真实备课与辅导场景下的使用评价如何记录（对应 `tasks.md` 4.1，当前只有组员陈述，没有原始记录）。
