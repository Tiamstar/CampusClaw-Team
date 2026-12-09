# 课程助手与教学技能

写给要配置课程助手的教师，以及要修改助手运行逻辑或技能目录的开发者：说明一门课的助手由什么组成、谁能改、技能目录里有什么，以及运行中配置变化时系统怎么处理。

## 规则

- 一门课只有一份公共助手配置（`CourseAssistantConfig`，课程一对一），全班成员读取同一份。课程成员 GET 可读；只有该课程 `Membership.role=teacher` 的账号能 PUT。其他课程的教师、`is_staff`、建课权限都不授予本课程的编辑权。
- 配置内容：AI 应用（`app_id`）、提示词模板、已绑定的内置技能、已绑定的共享 MCP 工具、知识库默认开关。
- 学生界面显示只读配置和版本号，应用切换、技能启停、提示词和工具绑定均禁用。学生仍可查看内置技能和自己上传的技能，用当前课程应用发起对话。
- 知识库开关只是默认值；学生每条提问可用 `use_course_materials` 覆盖，覆盖不写回配置。
- 课程配置只能绑定内置技能和平台共享的 MCP 服务。个人上传的技能与个人 MCP 服务器保持私有：上传、查看、删除按所有者控制，不能绑定到课程，保存课程配置时也不会被公开。这样做是为了避免教师保存配置时把个人提示词或外部服务凭据带给全班。
- 迁移 0016 之前的每账号 `AssistantConfig` 与 `UserSkill` 原样保留，不转入课程配置，课程运行也不再读取它们。
- 旧内置技能 ID 按 `LEGACY_SKILL_IDS`（10 项映射）在读取和保存时解析为新 ID；GET 不覆盖已存储的值。

### AI 应用（9 个）

定义在 `backend/core/skill_catalog.py` 的 `APPS`。切换应用且未显式给出 `skill_ids` 时，技能列表重置为该应用的默认技能。

| id | 名称 | 默认技能 |
| --- | --- | --- |
| general | 课程循证答疑 | course-guide |
| lesson | 教师备课 | lesson-plan-builder, differentiated-instruction |
| assessment | 作业与测评 | quiz-generator, rubric-builder, student-feedback-writer |
| tutor | 一对一学习辅导 | socratic-tutor, worked-solution-review, teach-back |
| exam | 错题与复习 | misconception-detector, spaced-review, flashcards |
| code | 编程实验辅导 | programming-tutor |
| research | 论文与学术阅读 | academic-reading |
| writing | 写作反馈 | student-feedback-writer, rubric-builder |
| question-bank | 教师试卷与题库 | question-bank |

### 技能目录（18 项）

以 `backend/core/teaching_skills/catalog.json` 为准：13 项改编自 MIT 许可的公开技能库（固定到提交号，中文改编，版本号形如 `82b4a73c+campus.1`），5 项为项目自建。选型与来源调查见 [teaching-skills 研究](../research/teaching-skills.md)。

| 分类 | 技能 id | 来源 |
| --- | --- | --- |
| 备课设计 | curriculum-mapper, lesson-plan-builder, differentiated-instruction | SkillMe 教学工具包（改编） |
| 作业测评 | quiz-generator, rubric-builder, student-feedback-writer | SkillMe 教学工具包（改编） |
| 个别辅导 | socratic-tutor, worked-solution-review, teach-back | AI Teaching Skills（改编） |
| 错题复习 | misconception-detector, spaced-review, flashcards | Edu Agent Skills（改编） |
| 编程实验 | programming-tutor | Edu Agent Skills（改编） |
| 资料研读 | course-guide, academic-reading | 自建 |
| 作业测评 | learning-analytics, exam-bank, question-bank | 自建 |

目录项带 `tool_refs`（运行时可调用的内置工具，目前只有 `course-guide` 声明了 `search_course_knowledge`、`list_course_materials`）。技能的 `scripts/` 由隔离执行容器运行，`run_skill_script` 仅在所选技能含脚本时注册。

### 与“解题引导/作业批改/错题讲解”的关系

这三项课程要求的业务技能不在目录里。它们是服务端后台任务，技能标识为 `problem-guidance@1.0.0`、`homework-grading@1.0.0`、`wrong-answer-explanation@1.0.0`，开关在 `coursework-settings`，不经过课程助手配置。任务流程见 [coursework](coursework.md)，用量与告警见 [observability](observability.md)。目录中的 `socratic-tutor` 是对话里按需读取的辅导技能，二者互不替代。

## 接口

| 路由 | 方法 | 角色与结果 |
| --- | --- | --- |
| `courses/{id}/assistant/` | GET | 课程成员；返回配置、`revision`、`can_edit`；未保存过返回内存默认 v0，不写库。非成员 404 |
| `courses/{id}/assistant/` | PUT | 仅本课程教师，否则 403；见下表 |
| `agent/catalog/` | GET | 已登录用户；返回 9 个应用、内置与个人技能摘要、当前模型提供方与名称 |
| `agent/skills/upload/` | POST | 上传个人技能（`SKILL.md` 或 ZIP），201 返回 `upload-{id}` |
| `agent/skills/{id}/` | GET / DELETE | 技能详情；删除仅限个人上传，内置技能 400 |
| `agent/threads/{id}/tool-test/` | POST | 手动测试已绑定的工具，候选集与对话相同 |
| `agent/threads/{id}/traces/` | GET | 最近 20 次运行及事件（不含 delta） |

完整路由表见 [api.md](../api.md)。

### PUT 校验

| 字段 | 规则 |
| --- | --- |
| `revision` | 必填整数，必须等于当前版本，否则 409 |
| `app_id` | 必须是 9 个应用之一 |
| `template` | 字符串，最多 12000 字符；变量 `{{course}}`、`{{question}}` |
| `skill_ids` | 最多 20 项，去重，必须全部是内置技能 |
| `mcp_refs` | 最多 20 项，格式 `tool_name@server-name`，只能引用已连接的共享服务（内置工具名直接通过） |
| `use_knowledge` | 严格布尔值 |

全部校验通过后一次写入；成功后 `revision` 加 1，审计记录操作者、课程和版本（动作 `assistant.configure`），不记录提示词正文。

个人 MCP 服务器管理（`agent/mcp/`）限 `is_staff`、有建课权限或任一课程教师的账号，只能操作自己名下的服务器；详见 [mcp](mcp.md)。

个人技能上传限制：单文件 2 MB；ZIP 最多 40 个文件、解压后合计 2 MB，路径不得含 `..`、绝对路径或反斜杠，必须且只能有一个 `SKILL.md`，参考文件扩展名限 md/txt/json/csv/yaml/yml/py/js/sh；单个文件正文 50000 字符；YAML 头部用 `safe_load`。

## 运行与撤权

- 对话和手动工具测试都加载课程公共配置。运行上下文记录应用、展开前的模板、技能 ID/名称/版本、知识库偏好和工具引用，旧运行缺少版本字段时保持原格式，不补造。
- 开启知识库默认时，每条提问先做混合检索（取前 4 个片段，检索方式见 [materials](materials.md)）。无命中时直接返回固定的“未命中”回复，不调用模型。
- 一次回复最多 6 轮工具调用。每个模型轮次、每段流式输出、工具执行前后和回答结束前，都会重新检查：对话所有权、用户启用状态、课程成员关系、`CourseAssistantConfig.revision` 是否仍等于运行开始时的值。MCP 工具在执行入口还会核对共享/连接/发现状态和工具定义；脚本与 MCP 返回后，保存返回文件之前再查一次。
- 配置更新后，旧运行在下一个检查点停止，保留已发送的部分和失败记录，用户需重新提问；已发给浏览器的文本无法撤回。
- 模型或网络调用期间不持有数据库事务。检查与下一步执行之间仍有短暂竞态，已发出的外部 RPC 不能回滚；保证的是按步骤重查并阻止后续输出，不是外部副作用的撤销。

### 并发与失败路径

- PUT 先对 `Course` 行加 `select_for_update`，在锁内重新确认教师身份，再比较 `revision`。两个并发保存只有一个成功，另一个得到 409，需刷新后重试。
- 状态码：非成员 404；成员越权写 403；教师权限在锁内被撤销 403；`revision` 缺失或过期 409；字段非法 400。

## 配置

模型协议、模型名和密钥见 [configuration.md](../configuration.md)。课程助手本身没有环境变量。

## 如何验证

```bash
# 目录与应用数量（预期 18 / 9 / 13 项 MIT 改编）
python3 -I -c "import json;d=json.load(open('backend/core/teaching_skills/catalog.json'));print(len(d), sum(x['license']=='MIT' for x in d))"
grep -c default_skill_ids backend/core/skill_catalog.py

# 后端回归（需先 make prepare 启动 db）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_course_assistant core.test_platform --noinput

# 前端
cd frontend && npx vitest run tests/teachingStudio.test.ts
```

`core.test_course_assistant` 覆盖：GET 默认值不写库且旧个人记录不变、私人技能与服务不会被公开、非法类型不落库、同版本两线程并发只有一个成功、已绑定的注册表在执行时重查版本和共享服务、学生流式使用教师配置且中途更新后停止。

证据：[reports/teaching-evaluation.json](../../reports/teaching-evaluation.json) 与 [reports/teaching-update.md](../../reports/teaching-update.md)（技能目录用真实模型调用的验证）。

## 已知限制

- 每段流式输出增加数次数据库读取，没有做压力测试。
- 一个课程助手只能选一个应用，不支持按学生或分组差异化配置。
- 个人 MCP 服务器不会用于课程助手；需要课程使用的服务必须由平台配置为共享。
- 个人上传的技能脚本只在隔离容器中运行（默认无网络、35 秒上限），目录技能的上游原文仅供对照，中文改编版才是执行流程。
- 复习类技能只输出建议，不会自动创建日程。
