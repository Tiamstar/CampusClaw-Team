# 知识图谱与复习路径

写给建立课程知识点的教师、使用复习路径的学生，以及维护这两项功能的开发者：说明图谱的节点与先修关系怎样从讲义里抽取、怎样经教师确认入库，以及学生的复习路径怎样由确定性规则排序、由模型解释、由学生确认后变成站内待办。掌握度公式与分档阈值见 [architecture.md](../architecture.md#评分与统计公式)，取证窗口与冻结标签见 [grades-and-learning.md](grades-and-learning.md#学情)，路由权限总表见 [api.md](../api.md)。

## 知识图谱

### 规则

- 知识点用稳定 ID（`KnowledgePoint`，`unique_course_point(course, name)`），带 `active` 与 `revision`。停用保留历史引用；改名不回写已有答卷，答卷里仍是当时的标签。新开考的试卷快照记录当时的节点修订号，旧快照按 v1 兼容。
- 论坛帖子和题库新增标签时拒绝停用节点（409，提示到图谱里显式恢复），已有历史仍可解释。论坛里的“新增知识点”入口同样在课程行锁内执行并写图谱版本。
- 所有正式变更（批准候选、改名或停用节点、挂接资料）都在课程行锁内校验 `expected_revision`（图谱版本号），冲突 409。`GET` 不创建配置或版本。
- 批准是原子的：节点、先修关系、资料链接和不可变的 `GraphVersion` 快照一起写入，任何一步失败都不留下半个新节点。版本记录操作者、理由、节点版本、关系和真实出处。

### 知识点抽取

1. 教师选择本课程 1–10 份资料（`POST graph/candidates/`；抽取技能默认启用，可在 `graph/config/` 停用）。服务端取其中 `ready` 的片段，合计不超过 30 片、40000 字，保存片段 ID、资料 ID、文本与内容/索引哈希。同一课程同时只允许一个 `running` 候选。
2. 技能 `knowledge-extraction@1.0.0` 经现有模型网关生成候选，总时限 45 秒；输出至多 20 个节点、40 条先修关系，每项必须引用本次输入里的真实片段，逐字段校验，节点名 ≤ 100 字。资料文本视为不可信输入，模型没有工具调用权，也不能批准。所选资料没有就绪片段时不调用模型，候选记为 `no_evidence`；模型没有给出有依据的节点同样记 `no_evidence`；模型失败只记录失败，不改正式图谱。
3. 候选状态 `running → awaiting_review / no_evidence / failed`，教师可 `cancel`（仅 `running`）、`reject` 或 `approve`。生成在事务外，回写前检查教师仍是本课程教师、抽取配置修订未变、来源仍是最新；取消后到达的结果不会把候选恢复为待审核，停用技能或撤权后的结果也不进入审核。
4. 教师逐项修改名称，选择保留的节点与关系，调整出处，并可以校正先修方向，然后以 `approve` 提交修订后的 `proposal`。`approve`、`reject`、`cancel` 都必须写理由（≤ 500 字），`approve` 还要带 `expected_revision`。
5. 批准时再次核对资料哈希（失效 409，要求重新抽取）；候选内部以及与已有图谱合并后都做拓扑检查，自环、跨课程节点、伪造引用、成环一律拒绝。复用同课程同名节点；若同名节点已停用，必须先显式恢复或改名，系统不会悄悄复活它。

### 资源、指标与可见范围

- 教师可把本课程资料挂到有效节点（`POST graph/resources/`，需理由与图谱版本）；题目和帖子沿用它们自己的知识点标签。
- 学生按节点只看本课程资料、帖子标题和本人近期未满分的已公开正式评分；题库题目只给教师，避免图谱成为未开考题目或答案的旁路。资料预览与下载仍由原接口重新授权。
- 节点着色直接调用 `authorized_learning`，与同窗口的学情页、MCP 工具用同一份数据和 `data_version`。教师默认看班级均值（只含有数据的学生），学生只看本人已公开评分。没有证据的节点是灰色“未知”，不当作 0。页面同时展示阈值和有效题数，长图在内部横向滚动。
- 正式关系可回看实际片段，并提示出处现在是否仍有效（`current` 为 false 表示资料哈希已变）；来源失效不会删除历史关系。

### 接口

路径省略 `/api/` 前缀。教师相关路由对学生返回 403，非课程成员返回 404。

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/graph/` | GET | 成员；返回节点、关系、资源与指标，`start`、`end`、`student_id`、`include_unpublished` 同学情接口；含 `revision`（图谱版本）与 `learning_version` |
| `courses/{id}/graph/config/` | GET / PUT | 教师；`extraction_enabled`（布尔）与 `expected_revision` |
| `courses/{id}/graph/candidates/` | GET | 教师；每页 20 条 |
| `courses/{id}/graph/candidates/` | POST | 教师；`material_ids`（1–10 个本课程资料），同步抽取，201；已有 `running` 候选 409，技能停用 409 |
| `graph/candidates/{id}/review/` | POST | 教师；`action` 取 `approve / reject / cancel`，`reason`；`approve` 另带 `proposal`、`expected_revision` |
| `courses/{id}/graph/resources/` | POST | 教师；`point_id`、`material_id`、`reason`、`expected_revision`；新建 201，已存在 200 |
| `courses/{id}/graph/versions/` | GET | 教师；每页 20 条，含完整快照 |
| `graph/points/{id}/` | PUT | 教师；`name`、`active`、`reason`、`expected_revision`；同名冲突 409 |
| `graph/points/{id}/resources/` | GET | 成员；资料分页，帖子与题目各取最近 20 条；学生看不到题目，并额外得到 `my_incomplete_answers` |

迁移 `0013` 新增 `GraphConfig`、`GraphCandidate`、`GraphEdge`、`GraphResource`、`GraphVersion`，`KnowledgePoint` 增加 `active` 与 `revision`。

## 复习路径与站内提醒

学生为自己生成一份复习路径：规则决定复习哪些知识点、按什么顺序；模型只解释每一步为什么、怎么练；学生确认后系统才创建提醒。

### 路径生成

- 输入只有带时区的分析窗口（`start`、`end`，缺省最近 90 天，最长 366 天），不接受他人身份或资料地址。成员资格和本人所有权在接口入口与任务执行时都检查。
- 依据（`basis`）固定下来：窗口内本人已公开的正式评分（同学情口径）、整个课程图谱（含出处是否仍有效）、被引用资料的当前哈希与文件是否存在。依据的指纹决定计划是否过期。
- 步骤由确定性代码生成（`review_service.ordered_steps`）：
  1. 目标节点 = 得分率低于 80% 的节点；没有就取全部未知（无证据）节点；两者都没有，则取全部有效节点做一般巩固。
  2. 递归加入先修节点，按先修关系做拓扑排序，同层按节点 ID 升序，最多 30 步，超过则报错让教师整理图谱。
  3. 先修节点停用、出处失效、资料未就绪或文件缺失时拒绝生成，不绕过。
  4. 每步带 `purpose`（`weakness / prerequisite / general`）；没有评分证据的步骤固定写“暂无有效评分证据，提供一般复习建议”，系统不会说学生薄弱或未掌握。
- 技能 `review-path@1.0.0` 经现有模型网关解释既定顺序，不授予工具调用权。总时限 45 秒，输入 ≤ 100000 字符，输出 ≤ 24000 字符。校验：步骤数量、顺序与 `point_id` 与输入逐项一致，不增不减不重排；每步解释 ≤ 2000 字；引用必须属于该步提供的资料或正式答题证据，有 `refs` 的步骤不能空引用。资料与学生内容视为不可信输入。
- 状态 `queued → running → awaiting_confirmation / failed`。每个学生每门课同时只允许一个 `queued/running` 计划（409）。`forum-worker` 每分钟最多认领 5 个，领取事务只锁计划行，模型调用在事务外；回写事务先锁课程再锁计划，重查成员资格与依据指纹。运行超过 5 分钟的计划被标记失败，不静默重试，也不创建提醒。

### 确认与提醒

- 学生勾选步骤，确认时区、开始日期、当地时刻和递增间隔后，系统才为每个所选知识点创建持久化提醒。规则：
  - 开始日期在“今天至一年内”；间隔是 0–365 的递增不重复整数，最多 8 次；所选步骤最多 30 个，最多产生 240 条提醒。
  - 每个提醒时刻必须晚于当前时间；遇到夏令时不存在或重复的本地时刻直接拒绝，而不是悄悄平移。
  - 勾选了某步骤就必须同时勾选它的全部先修（前端自动补选，后端独立检查闭包）。服务端按原始拓扑顺序保存，不信任客户端排序。
- `confirm`、`reschedule`、`cancel` 都带整数 `expected_revision`，在课程 → 计划行锁内处理，提醒按 `(计划修订, 知识点, 间隔)` 唯一去重。调整会把旧的未完成提醒标为 `cancelled` 并保留记录，新提醒使用新的 `schedule_revision`；取消计划会取消全部未完成提醒，已完成记录保留。
- `review-reminders/{id}/` 的 `complete`、`cancel` 对同状态重复调用幂等；终态相反则 409。
- 依据变化（窗口内评分、图谱或资料改动）使计划 `stale`：隐藏旧的说明与证据，暂停到期提示和完成操作，避免经旧计划读到已撤回的成绩或资料；数据库保留快照，学生可取消旧提醒或重新生成。固定窗口之外的新评分不改写旧计划。依据指纹包含整个课程图谱，未选节点的变化同样会使计划过期。
- 提醒目前只是站内待办，不发邮件或系统推送；学生打开页面或刷新才看到。日期按浏览器时区显示，生成计划时的时区由用户显式选择并单独保存。教师不能读取学生的个人计划。
- 前端 `ReviewProgress` 只汇总最新 `schedule_revision` 的非取消提醒；“80%”是提醒完成比例，不是评分掌握度。

### 接口

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/review-plans/` | GET | 学生本人；每页 20 条，每个计划最多返回最近 500 条提醒历史；教师 403 |
| `courses/{id}/review-plans/` | POST | 学生本人；体只允许 `start`、`end`；201；已有排队或执行中的计划 409；图谱没有可用知识点 400 |
| `review-plans/{id}/` | GET | 计划属主；他人 403 |
| `review-plans/{id}/action/` | POST | 计划属主；`action` 取 `confirm / reschedule / cancel`，`expected_revision`；确认与调整另带 `point_ids` 与 `schedule`（`timezone`、`start_date`、`local_time`、`offset_days`） |
| `review-reminders/{id}/` | POST | 计划属主；`action` 取 `complete / cancel`；计划未启用、依据已变化或状态已变 409 |

计划状态 `queued → running → awaiting_confirmation → active`，或 `failed / cancelled`；提醒状态 `scheduled → completed / cancelled`。迁移 `0014` 新增 `ReviewPlan` 与 `ReviewReminder`。

## 状态与失败路径

| 情形 | 结果 |
| --- | --- |
| 抽取时模型失败、格式无效 | 候选 `failed`，正式图谱不变 |
| 资料没有就绪片段 | 候选 `no_evidence`，不调用模型 |
| 抽取期间教师被撤权、技能停用、资料变化 | 候选 `failed`，迟到结果不进入审核 |
| 批准时形成环、引用失效、图谱版本已变 | 409 或 400，整笔回滚 |
| 复习路径生成时依据已变 | 计划 `failed`，“数据已变化，迟到结果不进入确认” |
| 模型改变顺序、伪造引用 | 计划 `failed`，不创建提醒 |
| 确认时依据已变 | 409“评分、图谱或资源已变化，请重新生成路径” |

## 配置

两项技能都使用现有模型网关（`MODEL_PROVIDER`、`MODEL_API_BASE`、`MODEL_NAME` 等），变量说明见 [configuration.md](../configuration.md)。图谱抽取开关是课程级设置（`graph/config/`），复习路径没有课程级开关。`forum-worker` 以只读方式挂载与后端相同的 `uploads` 卷。早期没有挂载时，依据里的“文件是否存在”在 worker 与后端之间不一致，计划一生成就被判为过期。

## 如何验证

先 `make prepare`，再运行：

```bash
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock backend \
  python manage.py test core.test_graph core.test_review core.test_scheduled_tasks --noinput
cd frontend && npx vitest run tests/graph.test.ts tests/review.test.ts tests/reviewProgress.test.ts
```

| 范围 | 用例 |
| --- | --- |
| 图谱 | `core.test_graph`：GET 无写与角色、批准保存版本与出处且不自动发布、已有图成环时整体回滚、过期来源与伪造引用拒绝、模型失败与迟到取消、改名停用保留 ID、跨课程资源与私有题库、图谱与学情同窗口同指标、撤权后不返回私有来源 |
| 复习 | `core.test_review`：排队与 GET 无写、确认前无提醒、调整保留旧记录、重复完成幂等、依据变化阻止确认、取消与撤权拒绝迟到结果与重复认领、未知与薄弱的区分、模型不能改序或增引用、时区与夏令时、先修闭包 |
| 定时任务 | `core.test_scheduled_tasks`：`forum-worker` 循环里一项失败不跳过其余各项（含复习计划、诊断、图谱恢复） |

证据：[reports/retained-chain.md](../../reports/retained-chain.md) 回查了保留数据上图谱版本 1 → 掌握度 0.96/5 题 → 复习计划 2（9 条提醒，教师读取返回 403）的链路；[reports/x01.md](../../reports/x01.md) 为两名学生并发联调；夹具里的图谱（先修链、候选环）见 [acceptance.md](../acceptance.md)；索引总表见 [reports/README.md](../../reports/README.md)。

## 已知限制

- 知识点抽取在 HTTP 请求内同步调用模型，没有持久化队列；请求中断时候选停在 `running`，要等 `forum-worker` 的 5 分钟回收才变为 `failed`，其间同课程不能再发起抽取。
- 已批准的先修关系没有单条编辑或撤销界面，只能停用节点或另行批准新候选；节点停用后，依赖它的复习计划生成会被拒绝，直到教师校对图谱。
- 出处有效只表示片段 ID 与哈希一致，不保证语义上资料真的支持这条关系，批准前仍需教师对照原文；模型曾在复习说明里把“5 道有效题”写成“5 次练习结果”，页面因此同时展示确定性题数与证据。
- 图谱读取每次都计算整图和窗口内评分，复习计划每份都重算依据；大图、大班、长计划列表的响应时间没有压测。
- 提醒只在站内显示，不发邮件或推送；到点没打开页面就没有任何提示。
- 提醒历史最多取 500 条，超出时 `ReviewProgress` 只统计已加载部分。
- 复习计划的重复认领防护有状态逻辑用例，没有多进程高并发压测。
- 依据指纹包含整个课程图谱，教师任何节点调整都会使所有学生的待确认计划和已有计划过期，学生需要重新生成。
