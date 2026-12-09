# teaching-catalog Specification

## Purpose
规定内置教学技能目录的内容与边界：技能覆盖备课、测评、辅导、错题复习、编程实验与资料研读六个方向且来源可追溯；教师按应用方向为全班绑定推荐技能；脚本工具只在技能带脚本时出现；常规测试与真实模型验证严格分开。目的是让教师选到的每一项技能都能说清出处，让学生在课程助手中只会用到教师选定的内置技能。

## Requirements

### Requirement: EDU-001 教学目录与可追溯来源

系统 SHALL 提供覆盖备课设计、作业测评、个别辅导、错题复习、编程实验、资料研读六个方向的内置教学技能目录；改编自上游的技能 MUST 记录 40 位来源提交、MIT 许可并保留上游原文；目录接口 MUST NOT 返回技能正文与资源内容。

#### Scenario: 查看目录与详情
- **GIVEN** 用户已登录
- **WHEN** 请求 `GET /api/agent/catalog/`，再请求 `GET /api/agent/skills/learning-analytics/`
- **THEN** 目录中的技能含 `category`、`source`、`version`、`license`，且没有 `instructions`、`resources`、`binary_resources` 字段
- **AND** 详情的 `resources` 含 `scripts/summarize_numbers.py`

#### Scenario: 改编技能的来源完整
- **GIVEN** 目录中带 `upstream` 的每一项技能
- **WHEN** 检查其元数据与资源
- **THEN** `upstream.commit` 长度为 40，`source_url` 含该提交号，`license` 为 `MIT`，`resources` 含 `references/upstream.md`

#### Scenario: 退役技能与他人私有技能
- **GIVEN** 技能 `codex-jupyter-notebook` 已退役，另一位用户上传了私有技能
- **WHEN** 当前用户请求这两项技能的详情
- **THEN** 两个请求均返回 404，不返回任何私有内容

#### Scenario: 未登录访问目录
- **GIVEN** 请求未携带有效令牌
- **WHEN** 请求 `GET /api/agent/catalog/`
- **THEN** 返回 401

### Requirement: EDU-002 应用推荐与绑定兼容

系统 SHALL 在任课教师切换 AI 应用时，将该应用的推荐技能绑定到课程助手配置，其余配置字段保持原值；课程助手 MUST 只接受内置技能、MUST 校验教师身份与配置版本；历史技能 ID SHALL 在读取时映射为当前 ID 且不改写已保存配置。

#### Scenario: 教师切换备课应用
- **GIVEN** 任课教师，课程助手配置版本为当前值
- **WHEN** `PUT /api/courses/{id}/assistant/` 提交 `app_id` 为 `lesson` 与当前 `revision`
- **THEN** 返回 200，`skill_ids` 为 `lesson-plan-builder` 与 `differentiated-instruction`，`revision` 加 1

#### Scenario: 未提供的字段保持原值
- **GIVEN** 配置的 `use_knowledge` 为 true
- **WHEN** 教师切换应用且请求不含 `use_knowledge`
- **THEN** 保存后的 `use_knowledge` 仍为 true

#### Scenario: 个人上传技能不可绑定
- **GIVEN** 教师已上传个人技能 `upload-N`
- **WHEN** 教师提交含 `upload-N` 的 `skill_ids`
- **THEN** 返回 400，已保存配置不变；学生请求 `GET /api/agent/skills/upload-N/` 返回 404

#### Scenario: 学生、过期版本与非法值
- **GIVEN** 学生角色用户，或教师持有过期 `revision`，或请求体含非法类型
- **WHEN** 提交课程助手配置
- **THEN** 学生得到 403；过期版本得到 409，并发写入中只有一个成功；`app_id` 为数组、`skill_ids` 为字符串、`use_knowledge` 为字符串均得到 400

#### Scenario: 历史绑定按映射解析
- **GIVEN** 已保存的 `skill_ids` 为 `data-analysis`、`codex-cloudflare-deploy`、`socratic-tutor`
- **WHEN** 任意成员 `GET /api/courses/{id}/assistant/`
- **THEN** 返回 `learning-analytics`、`socratic-tutor`，数据库中保存的原值不变

#### Scenario: 保存失败时界面恢复
- **GIVEN** 教师在助手工作室选择应用，保存请求失败
- **WHEN** 界面收到错误
- **THEN** 已选技能数量恢复为保存前的值，显示失败提示，且未触发新对话

### Requirement: EDU-003 脚本工具与真实服务验证

系统 SHALL 仅在已绑定技能含 `scripts/` 资源时向模型提供 `run_skill_script` 工具；常规测试 MUST 使用 mock 模型；真实模型验证 MUST 由显式命令触发，mock 运行不得被标记为真实调用。

#### Scenario: 纯提示技能不提供脚本工具
- **GIVEN** 课程助手只绑定 `lesson-plan-builder`
- **WHEN** 学生发起对话
- **THEN** 向模型声明的工具含 `read_skill`，不含 `run_skill_script`

#### Scenario: 含脚本技能提供脚本工具且限定路径
- **GIVEN** 课程助手绑定 `learning-analytics`
- **WHEN** 学生发起对话，模型调用 `run_skill_script` 且 `path` 不是该技能 `scripts/` 下的文件
- **THEN** 工具声明含 `run_skill_script`；非脚本路径的调用返回错误，沙箱未被调用

#### Scenario: mock 运行不冒充真实调用
- **GIVEN** `MODEL_PROVIDER` 为 `mock`
- **WHEN** 学生发起对话
- **THEN** 审计轨迹的 `llm_request` 中 `sent` 为 false，`endpoint` 为空，且不含请求头

#### Scenario: 未配置真实服务时拒绝验证
- **GIVEN** `MODEL_PROVIDER` 为 `mock` 或命令缺少 `--real`
- **WHEN** 执行 `python manage.py verify_teaching_skills`
- **THEN** 命令以错误退出，不创建账号与课程
