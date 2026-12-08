# 系统架构

写给要改后端、前端或 Compose 配置的开发者和评审者：说明有哪些服务、数据怎么流动、权限和一致性规则在哪里落地，以及所有功能共用的并发、幂等、worker 与"AI 草稿 → 教师确认"模式。各功能自己的限额和接口见 [features/](features/)，路由与权限总表见 [api.md](api.md)。

## 服务拓扑

`docker-compose.yml` 定义 12 个服务，默认启动 11 个（`sandbox-image` 只在 `--profile build` 下构建，`make up` 会先构建它）。生产覆盖 `deploy/compose.production.yml` 另加 `caddy`，见 [deployment.md](deployment.md)。

```text
浏览器 ──HTTP──> frontend (nginx :80)
                    │  /api/ /admin/ /static/ /health/  反向代理，/api/ 关闭缓冲以支持 SSE
                    ▼
                 backend (gunicorn + uvicorn worker ×2, :8000)
                    │ ORM / 行锁                │ HTTP                 │ HTTP
                    ▼                           ▼                      ▼
                  db (PostgreSQL 16 + pgvector)  campus-tools (MCP)   sandbox-runner ──docker.sock──> sandbox 容器
                    ▲  轮询领取任务              ▲ 邮件
   forum-worker / index-worker / exam-worker /   mailpit (SMTP)
   coursework-worker / skill-monitor（与 backend 同一镜像，不同启动命令）
```

| 服务 | 作用 | 宿主端口 | 健康检查与资源 |
| --- | --- | --- | --- |
| `db` | `pgvector/pgvector:pg16`；业务数据、向量、任务队列、审计都在这里，不引入消息队列 | 127.0.0.1:5434 | `pg_isready` |
| `mailpit` | 开发用 SMTP 与收件箱，验证码邮件在这里看 | 127.0.0.1:1026（SMTP）、8026（网页） | 无 |
| `sandbox-image` | 隔离执行用的镜像，只构建不运行 | — | profile `build` |
| `sandbox-runner` | 受控执行代理，挂载 `/var/run/docker.sock`，按固定接口拉起一次性沙箱容器；`SANDBOX_TOKEN` 鉴权 | 无 | 无 |
| `campus-tools` | 课程工具 MCP 服务（`mcp_server/`，stateless HTTP，`MCP_CAMPUS_TOKEN`） | 127.0.0.1:8101 | 无 |
| `backend` | Django + DRF，`ASGI`；启动时依次执行 `migrate`、`collectstatic`、`bootstrap_tools` | 127.0.0.1:8001 | `GET /health/`，数据库不可用返回 503 |
| `frontend` | Vue 3 + Vite 构建产物，nginx 托管并代理后端 | 127.0.0.1:5174 | `GET /health/` |
| `forum-worker` | `scan_forum_reminders --loop`，每 60 秒顺序执行 5 项定时任务（见下表） | 无 | 无；挂载 uploads 只读 |
| `index-worker` | `process_index_tasks --loop`，每 2 秒扫描索引任务 | 无 | 30 秒一次 `--health`；1 GiB |
| `exam-worker` | `process_exam_sources --loop`，每 2 秒处理试卷识别 | 无 | 同上；1 GiB；uploads 可写 |
| `coursework-worker` | `process_coursework_tasks --loop`，每 2 秒处理提交受理与作业 AI 任务 | 无 | 同上；1 GiB |
| `skill-monitor` | `monitor_teaching_skills --loop`，每 30 秒采样队列并评估告警 | 无 | `--health` 要求 120 秒内有心跳；256 MiB |

`forum-worker` 的名字是历史遗留：它实际承担全部"到点就做"的定时任务，而不只是论坛提醒。5 项任务放在同一个循环里，每项单独捕获异常，一项失败不会跳过后面几项（回归用例 `core.test_scheduled_tasks`）。

| 序 | 任务 | 函数 | 行为 |
| --- | --- | --- | --- |
| 1 | 论坛提醒 | `forum_service.scan_reminders` | 遍历全部帖子：已有教师答复的关闭待办；超过等待阈值仍无答复的给每位教师建待办；同时把运行超过 5 分钟的 AI 草稿标记失败 |
| 2 | 到期交卷 | `quiz_service.expire_attempts` | 对已过截止或所属测验已关闭的进行中答卷自动交卷 |
| 3 | 复习计划 | `review_service.scan_review_tasks` | 每轮最多处理 5 个排队计划；运行超过 5 分钟的标记失败 |
| 4 | 诊断报告 | `diagnostic_service.scan_diagnostics` | 每轮最多处理 3 份排队报告；运行超过 5 分钟的标记失败 |
| 5 | 图谱恢复 | `recover_graph_extractions` | 把运行超过 5 分钟的知识点抽取候选标记失败 |

其余四个 worker 的领取方式见"worker 领取与租约"。

技术栈：Python 3.13、Django ≥ 5.2、DRF、simplejwt；前端 Vue 3.5、TypeScript 5.9、Vite 6。后端模块按 `*_models.py`（表）、`*_service.py`（规则与计算）、`*_views.py`（HTTP、权限、事务边界）分层；视图负责授权与锁，服务层不直接读取请求。

## 权限矩阵

角色由 `Membership(course, user, role)` 决定，每个课程一行，`unique_course_user` 保证同一用户在同一课程只有一个角色。客户端声明的角色一律不信任。

| 对象或操作 | 本课程教师 | 本课程学生 | 非成员 |
| --- | --- | --- | --- |
| 资料、讨论、已批准图谱 | 管理 | 读取；参与讨论 | 拒绝 |
| 助手配置、技能启停、MCP 服务 | 管理 | 不可管理 | 拒绝 |
| 题库、试卷草稿、题组 | 仅所有者本人；答案键只在服务端，公布前不下发学生 | 只见冻结快照里已公开的字段 | 拒绝 |
| 学生作答与正式成绩 | 课程内管理；改分留原因并新增评分版本 | 仅本人，且遵循发布状态 | 拒绝 |
| AI 草稿（批改建议、诊断报告、知识点候选） | 审查并决定发布；诊断仅发起教师可管理 | 只读自己的已发布结果；候选对学生不可见 | 拒绝 |
| 成绩册、快照、导出 | 管理、发布、导出 | 只读本人一行的已发布快照 | 拒绝 |
| 学情与图谱指标 | 全班（可显式含未公开评分）或指定学生 | 仅本人且仅已公开评分 | 拒绝 |
| 复习计划与提醒 | 无权读取 | 仅本人确认、调整、取消 | 拒绝 |
| 审计事件、运维统计 | 查看 | 无权 | 拒绝 |

匿名帖子只对同学隐藏作者，教师与审计仍可追溯。课堂互动、笔记、公告、出勤未实现（见 [decisions.md](decisions.md)），矩阵不含这些对象。

## 状态与一致性

| 对象 | 状态与约束 |
| --- | --- |
| 测验 `Quiz.status` | `draft → published → closed`；`grades_published` 是独立布尔。存在进行中或待复核答卷时发布成绩返回 409；任何改分都把 `grades_published` 置回 False |
| 答卷 `QuizAttempt.status` | `in_progress → submitted`，只转换一次；提交后拒绝答案写入。`grading_status`：`pending → awaiting_review`（含简答或无答案键题）或 `finalized`，每次改分追加 `QuizGradeRevision` |
| 作业提交 | 每次提交新增 `SubmissionVersion`（`unique_submission_version`），旧版本不改。受理核对 `processing_status`：`pending → running → succeeded/failed`；评分另有 `SubmissionGradeRevision`，公开由 `published_at` 表示 |
| 成绩快照 | 不可变；`published_at` 为空表示未发布；来源或策略变化后 `stale`，学生端隐藏 |
| 资料索引任务 | `queued → running → succeeded / failed / cancelled`；同一资料只有一个 `queued/running` |
| 作业 AI 任务 | `queued → running → draft`（批改建议，待教师复核）或 `succeeded`（讲解、引导）或 `failed / cancelled` |
| 论坛草稿 | `running → awaiting_review / failed`，教师确认发布后写入公开回复 |
| 知识点候选 | `running → awaiting_review / no_evidence / failed / cancelled`，教师 `approve / reject` |
| 诊断报告 | `queued → running → draft → published`；`withdraw` 回到 `draft` 且需重新复核，`cancel` 终止 |
| 复习计划 | `queued → running → awaiting_confirmation → active`，或 `failed / cancelled`；提醒 `scheduled → completed / cancelled` |
| 工具确认 | `pending → executing → succeeded / failed`，或 `rejected`；超过 5 分钟的 `pending` 读作 `expired`；一次性，见 [features/mcp.md](features/mcp.md) |

到点的定义是 `server_now >= deadline`，此时拒绝保存。答卷的 `deadline = min(quiz.closes_at, 开考时间 + 时限)`，开考时写入答卷；保存、上传手写图、交卷都在行锁内用同一个 `deadline` 判断，定时任务延迟不会延长答题窗口。到期自动交卷使用最后一次成功保存的答案，客户端未保存的内容不进入评分。

## 评分与统计公式

所有金额式计算用 `Decimal`，只在展示时四舍五入。

| 项 | 规则 | 代码 |
| --- | --- | --- |
| 单选、判断 | 作答值属于答案集合得满分，否则 0 | `quiz_service.objective_grade` |
| 多选 | 作答集合与答案集合完全相等得满分，否则 0，没有部分分 | 同上 |
| 填空 | 去首尾空白后与教师维护的等价答案精确匹配，区分大小写 | 同上 |
| 简答、无答案键的题 | 分数为空，答卷进入 `awaiting_review`，教师复核后才有正式分 | 同上 |
| 作业来源取分 | 取最新版本；最新版本未批改时为 `awaiting_review`，不回退到旧分 | `gradebook_service.collect` |
| 测验来源取分 | 已完成复核的答卷中取总分最高，并列取较晚提交；随机卷用各自快照满分 | 同上 |
| 总评 | `Σ(得分 / 满分 × 权重)`，权重为百分比且合计恰好 100；`quantize(0.01, ROUND_HALF_UP)` | 同上 |
| 缺交、缺考、待复核、分值越界 | 分别标记为 `missing / in_progress / awaiting_review / invalid_score`，该生总评为空，不记零，不重分配权重 | 同上 |
| 全对率 | 得满分人数 / 有效作答人数；另给平均得分率 | `quiz_service.quiz_statistics` |
| 区分度 | 同一试卷快照内按总分降序，`g = floor(0.27 × N)`，上组平均得分率减下组平均得分率 | 同上 |
| 区分度不可计算 | `N < 8`、`g < 2`、上下组重叠、全部总分相同，返回 null；同分按 `student_id` 升序排列 | 同上 |
| 个人掌握度 | `Σ关联题得分 / Σ关联题满分`，每个标签各计一次；无有效题为未知（null），不当 0 | `learning_service.points_for` |
| 掌握度分档 | 低于 60% 待巩固（`consolidate`），60% 至不足 80% 发展中（`developing`），80% 及以上较稳固（`secure`） | `learning_service.band` |
| 班级掌握度 | 有数据学生的个人掌握度算术平均，同时返回有数据人数；无数据者不计零 | `learning_service.learning_data` |

学生可见的任何指标只用已公开的正式评分；教师查看未公开评分必须显式传参，响应带范围标记。取证窗口、标签冻结和趋势分桶见 [features/grades-and-learning.md](features/grades-and-learning.md)。

## 跨模块通用模式

### 权限校验的位置

授权在后端分五层执行，隐藏前端入口不算授权：

| 层 | 位置 | 做什么 |
| --- | --- | --- |
| 视图入口 | `errors.require_member(user, course_id, role=None)`（`forum_views.access` 是它的包装）、直接查 `Membership` 的视图 | 对象路由先取对象，再用对象自己的 `course_id` 校验成员与角色，不接受客户端传来的课程归属 |
| 写事务内 | 助手配置、改分、诊断、索引重试等 | 拿到行锁后再查一次教师身份，防止"校验通过后被撤权" |
| worker | `index_service.teacher_can_run`、`diagnostic_service.still_authorized`、`coursework_service.valid_basis` | 领取与回写时重查发起人资格、技能配置版本和依据指纹 |
| 读取投影 | `gradebook_service.authorized_grades`、`learning_views.authorized_learning` | 学生只得到本人且已发布的行；页面、图谱、MCP 共用同一函数 |
| MCP 与下载 | `data_mcp.endpoint`、`file_access.authorized_file` | 每次调用重查 Membership，不信任模型参数里的角色或用户 |

非课程成员访问课程级或资源级接口，一律得到 404 和固定响应体 `{"error":"资源不存在或无权访问"}`，与访问不存在的 ID 完全相同。原因：ID 是连续整数，403 与 404 的差别会让外班账号探测对象是否存在。是课程成员但角色不够返回 403；同课程内非所有者（他人答卷、他人提交文件、复习计划）也返回 403，因为同班本来就能看到这些对象存在。助手对话的 404 规则不变。实现在 `backend/core/errors.py`，用例 `core.test_error_contract`。

所有 `/api/` 请求（包括 401/403/404）由 `core.audit.RequestAuditMiddleware` 写一条 `AuditEvent`，字段为操作人、课程、动作、对象、状态码、请求号、技能标识、耗时、用量；业务关键动作另调 `record_audit`。审计只存元数据，不存请求体和模型文本。

各路由的角色与非成员响应见 [api.md](api.md)。

### 事务边界

- 事务内只做校验、行锁和写库。模型调用、嵌入、PDF 渲染、文件解析一律在事务外，拿到结果后开第二个事务回写。
- 回写事务必须重新检查：任务仍是 `running` 且 `lease_token` 一致、租约未过期、发起人资格、技能配置版本、依据指纹。任一不满足就把任务标记失败，迟到结果不生效。取消后的结果同理。
- 多对象写入要么全成要么全不成：图谱批准一次性保存节点、关系、资料链接和版本快照；上传同时写文件、资料、附件元数据与索引任务，失败时显式删除已落盘文件。证据见 [reports/risk-transaction.md](../reports/risk-transaction.md)。
- GET 不写业务表、不调用模型。需要"默认值"的配置（成绩策略、诊断设置、图谱设置）GET 返回内存中的默认对象，第一次 PUT 才建行。

### 幂等键与唯一约束

重复请求靠数据库唯一约束兜底，不靠"先查再写"。同键同内容返回原结果，同键不同内容返回 409。

| 操作 | 键 | 约束 |
| --- | --- | --- |
| 提交作业 | `submission_key`（非空时） | `unique_submission_request(submission, submission_key)` |
| 开考 | 学生 + 次数 | `unique_quiz_attempt(quiz, student, number)`，且先锁测验行 |
| 保存答案 | 请求幂等键 + `answer_revision` | `unique_quiz_save_key(attempt, key)` |
| 交卷 | 答卷状态 | 锁答卷行，已提交则直接返回当前结果 |
| 测验改分、作业改分 | 评分版本 | `unique_quiz_grade_revision`、`unique_submission_grade_revision` |
| 资料索引 | `request_key` | `unique_index_request(course, requested_by, request_key)`；`one_active_material_index` 限制每份资料一个活动任务 |
| 作业 AI | `request_key` | `unique_coursework_request`；`unique_active_coursework`、`unique_active_guidance` 限制活动任务 |
| 题库导入、试卷上传 | 16–64 位键 | `unique_question_import_key`、`unique_exam_upload_key` |
| 成绩快照 | 数据指纹 | `unique_grade_snapshot(course, fingerprint)`，同一数据重复生成返回已有快照 |
| 图谱关系、版本 | 前驱+后继；版本号 | `unique_graph_edge`、`unique_course_graph_version` |
| 复习提醒 | 计划修订 + 知识点 + 间隔 | `unique_review_reminder` |
| 成绩通知 | 事件键 | `unique_grade_notification_event(recipient, event_key)` |
| 论坛待办 | 帖子 + 教师 + 原因 | `unique_forum_todo` |
| 教师邀请码 | 码的 HMAC | 行锁消费，一次性 |

证据：[reports/risk-concurrency.md](../reports/risk-concurrency.md)（重复开考与并行交卷、两个消费者认领同一任务）。

### 行锁顺序

所有加锁都在 `transaction.atomic()` 内用 `select_for_update()`，按固定顺序，避免死锁：

| 域 | 顺序 |
| --- | --- |
| 测验（开考、交卷、改分、发布） | `Quiz` → `QuizAttempt`；生成随机或固定题目快照时在两者之间取 `Course` 与候选题目行 |
| 课程内其余写入 | `Course` → 具体对象。作业：`Course` → `Submission` → `SubmissionVersion`；作业 AI：`Course` → `Submission` → `CourseworkTask`；索引：`Course` → `MaterialIndexTask` → `KnowledgeEntry`；复习、诊断、图谱、成绩册：`Course` → 计划/报告/候选/策略 |
| worker 领取 | 只锁任务行并改状态，提交事务后才执行，领取事务内不再取别的锁 |

课程行是"课程内一切写入的串行点"：配置修订、图谱版本、成绩快照都因此无需额外的分布式协调。没有自动检查锁顺序的工具，顺序靠评审和上面两个并发用例保证。

### worker 领取与租约

队列在 PostgreSQL 里，没有外部消息中间件。领取与回收的共同规则：创建任务时同事务写入排队行；worker 轮询，用行锁把 `queued` 原子改成 `running` 并写 `lease_token`、`lease_until`；回写时校验 `lease_token`；租约过期的任务由后续扫描标记失败，不自动重放，由有权的人显式重试。

| worker | 领取 | 租约与回收 |
| --- | --- | --- |
| index-worker | 每轮最多 5 个，`Course` → 任务行锁；领取时重验教师身份与资料来源签名 | 租约 180 秒；每步校验 `lease_token` 与到期；过期标记 `worker_interrupted` |
| coursework-worker | 先 `scan_submissions`（每轮最多 20 个提交受理），再领取至多 3 个 AI 任务，`Course` → `Submission` → 任务 | 租约 180 秒，整体执行上限 150 秒；过期标记失败，健康检查在存在过期运行任务时失败 |
| exam-worker | `select_for_update(skip_locked=True)` 每轮取 1 个 | 租约 8 分钟；过期直接置失败并清 `lease_token`，不隐式续跑 |
| forum-worker | 复习与诊断按 `queued → running` 行锁领取 | 无租约字段，以 `started_at` 超过 5 分钟判失败 |
| skill-monitor | 单实例采样与评估 | 以 `SkillMonitorHeartbeat` 心跳判活 |

作业提交受理（`submission_processing`）用条件 `UPDATE` 领取：`pending`，或 `running` 且开始超过 3 分钟。它只核对作答与附件仍可读、学生仍在册，不评分、不调用模型。

停掉 worker 后，提交接口仍返回成功，任务停在 `pending/queued`，重启后继续处理。

### AI 草稿 → 教师确认

所有模型产出的内容都走同一条路径：模型只写草稿表，正式数据由有资格的人在独立请求里确认。

| 场景 | 草稿 | 确认动作 | 确认时的额外校验 |
| --- | --- | --- | --- |
| 论坛答疑 | `ForumDraft`（`awaiting_review`） | `POST forum/drafts/{id}/publish/`，`confirm=true` | 引用哈希再校验；内容不同 409；重复发布幂等 |
| 作业批改建议 | `CourseworkTask`（`draft`） | 教师逐项复核后保存评分并带 `ai_task_id`；公开是另一个请求 | 任务依据指纹未变，教师资格仍在 |
| 知识点抽取 | `GraphCandidate`（`awaiting_review`） | `approve`，需理由与图谱版本 | 资料哈希未变；合并后全图无环 |
| 学情诊断 | `DiagnosticVersion`（`draft`） | `review` 逐条勾选全部结论，再 `publish` | 依据指纹未变，修订后强制重新复核 |
| 复习路径 | `ReviewPlan`（`awaiting_confirmation`） | 学生确认时区、开始日期、间隔 | 先修闭包完整，依据未变，时刻无 DST 歧义 |
| MCP 写类工具 | `ToolConfirmation`（`pending`） | 用户在对话里 confirm | 参数摘要绑定，5 分钟，一次性 |

共同规则：

1. 模型没有工具调用权、不决定资格和发布，只输出结构化文本。
2. 输出必须通过结构校验和引用校验：引用须落在本次输入的证据集合里，伪造、重复或超长的整体拒绝。
3. 没有证据就不调用模型，返回"暂无证据"类结果。
4. 确认请求在事务内重查依据；依据变化时旧草稿失效而不是自动重算，数据库仍保留历史。
5. 模型失败不改正式数据，不记零分。

### 依据指纹

诊断、复习路径、成绩快照、学情页都用对"可见数据"的哈希（`fingerprint`，SHA 摘要）记录自己依据了什么。读取时重新计算，不一致即视为过期：隐藏正文和导出，禁止确认或发布。指纹宁可多失效，不少失效，所以图谱里任何节点变化也会使与它无关的旧报告过期。

### 时间与错误

- 数据库存 UTC，接口返回带时区的 ISO 8601；课程时区只用于论坛阈值与复习提醒的本地时刻，判分不使用浏览器时间。
- 错误不返回堆栈、密钥或模型原始输出；模型异常统一为固定中文提示，详细原因只进审计状态码。
- 状态码语义见 [api.md](api.md#约定)。

## 如何验证

先 `make prepare` 生成 `.env`、启动 db 并构建 backend 镜像，再运行：

```bash
# 服务清单：应输出 11 个服务名（不含 sandbox-image）
docker compose config --services

# 并发、幂等、worker 领取、定时任务隔离、权限回归
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock backend \
  python manage.py test core.test_quiz core.test_index_tasks core.test_scheduled_tasks core.test_baseline_security --noinput
```

| 规则 | 回归用例 | 证据 |
| --- | --- | --- |
| 重复开考与并行交卷只落一份 | `core.test_quiz.QuizConcurrencyTests.test_repeated_start_and_parallel_submit_only_one_grade` | [reports/risk-concurrency.md](../reports/risk-concurrency.md) |
| 两个 worker 不重复认领 | `core.test_index_tasks.IndexTaskTests.test_parallel_claims_do_not_duplicate_execution` | 同上 |
| 上传失败整体回滚 | `core.test_index_tasks.IndexTaskTests.test_upload_rolls_back_material_file_and_task_when_enqueue_fails` | [reports/risk-transaction.md](../reports/risk-transaction.md) |
| 撤权后工具被拒 | `core.test_baseline_security.ToolReauthorizationTests.test_revocation_between_prompt_and_tool_execution` | [reports/risk-authz.md](../reports/risk-authz.md) |
| 定时任务单项失败不影响其余 | `core.test_scheduled_tasks.*` | [reports/review-01.md](../reports/review-01.md)（含红绿提交号） |

全部审核与门禁证据的入口是 [reports/README.md](../reports/README.md)。

## 已知限制

- 数据库是单点：没有主备、没有连接池，`backend` 启动命令内含 `migrate`，多副本同时启动会并发迁移。
- `sandbox-runner` 挂载宿主 Docker socket 且以 root 运行，等同宿主 root 权限，只适合专用主机；沙箱容器以 `cap_drop ALL`、`no-new-privileges`、只读文件系统、非特权用户、内存与 CPU 限额缓解，浏览器模式需要出网，其余模式禁网。
- backend、mcp_server、sandbox_runner 镜像是单阶段构建且未设置非 root 用户；backend 镜像含全部源码、测试和一次性验证命令。
- `forum-worker` 没有健康检查，也没有租约字段，崩溃只能靠 `restart: unless-stopped` 和 5 分钟失败回收发现；论坛提醒每分钟遍历全部帖子并逐帖加行锁，帖子数量增大后单轮耗时线性增长，没有压测。
- 知识点抽取是 HTTP 请求内同步调用模型，不进队列；请求超时或被中断时只能靠 worker 的 5 分钟回收把候选标记失败。
- 复习与诊断的领取事务只锁任务行；两个 forum-worker 同时领取同一行依靠 `status` 复查，已有状态逻辑用例，没有多进程压测。
- 锁顺序（测验域 `Quiz` → `Course`，其余 `Course` → 对象）没有自动检查；新增写路径需要人工对照"行锁顺序"表。
