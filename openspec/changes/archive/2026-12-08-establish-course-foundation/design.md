# 底座接入设计

## Context

底座来自个人项目 v0.1.0（来源与差异见 [基线记录](../../../../docs/history/baseline-v0.1.0.md)），栈为 Vue 3 + TypeScript、Django 5.2 + DRF + SimpleJWT、PostgreSQL 16（pgvector）。`docker-compose.yml` 定义的服务：

| 服务 | 作用 |
| --- | --- |
| `db`、`backend`、`frontend` | PostgreSQL、Django（gunicorn + uvicorn worker）、nginx 静态页并反代 `/api/` |
| `index-worker` | `process_index_tasks --loop`，讲义解析与向量写入 |
| `coursework-worker` | `process_coursework_tasks --loop`，作业提交受理（`scan_submissions`）与作业 AI 草稿 |
| `exam-worker` | `process_exam_sources --loop`，试卷识别 |
| `forum-worker` | `scan_forum_reminders --loop`，每 60 秒依次执行论坛提醒、测验到点交卷、复习任务、诊断报告、图谱抽取恢复五项扫描 |
| `skill-monitor` | `monitor_teaching_skills --loop`，技能指标采样与告警评估 |
| `campus-tools`、`sandbox-runner` | 内置 MCP 工具与隔离代码执行 |
| `mailpit` | 本地测试邮箱 |

教师/学生、课程成员关系和 Compose 之外的运行方式见 [架构说明](../../../../docs/architecture.md)；接口清单见 [api.md](../../../../docs/api.md)。

## Goals / Non-Goals

目标：把 proposal 中的四类行为（主路径、AI 平台、安全、交付）写成可逐条判定的规约，并在代码中找到对应测试。非目标见 [proposal 的 Non-goals](proposal.md#non-goals)，本文不重复。

## Decisions

### D1 班级隔离在服务端数据访问层实现，列表和按 ID 访问都校验

授权链：请求认证（JWT）→ 由 URL 中的资源 ID 解析出该资源所属课程 → 查 `Membership(course, user)` 取角色 → 校验角色与资源归属 → 执行 → 审计。实现落在：

- `views.member(user, course_id, role)`：成员与角色判定，所有课程级视图入口调用。
- `file_access.authorized_file`：文件下载与预览的唯一入口；非课程成员对任何文件一律 404（与不存在的文件一致），同课程内读取他人提交文件返回 403。
- `errors.require_member(user, course_id, role)`：按真实 `Membership` 判定，非成员抛 404，角色不够抛 403；课程级与资源级视图统一经它（或 `views.member`）进入。
- 列表接口以 `course_id` 过滤后再返回，详情接口先取对象再比对对象所属课程；请求体中的 `course_id` 不参与授权。
- worker、检索、MCP 工具在执行时重新检查成员关系（`test_tool_confirmation`、`test_index_tasks` 覆盖撤权后迟到执行）。

备选方案：

- 只在前端隐藏入口：放弃，直接请求接口即可绕过。
- 用中间件按 URL 里的 `course_id` 统一拦截：放弃，`/api/files/<id>/`、`/api/submission-versions/<id>/` 这类路径不含课程 ID，中间件拿不到归属。
- PostgreSQL 行级安全（RLS）：放弃，需要为每个连接设置会话变量，与 Django 连接池和 ORM 迁移不契合，维护成本高于视图层集中校验。

备选方案之二（非成员返回码）：对非成员返回 403。放弃原因：403 与 404 的差别让外班用户能枚举哪些 ID 存在；改为 404 后，存在与不存在的响应完全相同（见 D10）。

### D2 认证：JWT Bearer 授权 API，Cookie 会话只服务 `/admin/`

`REST_FRAMEWORK` 只启用 `JWTAuthentication`，默认权限 `IsAuthenticated`（未登录 401）。仅携带 Cookie 的请求不能授权 API 写入（`test_baseline_security` 的 `test_cookie_jwt_cannot_authorize_api_writes`）；后台登录需 CSRF 令牌。备选"全站 Session + CSRF"被放弃：前端是独立 SPA，需要跨端口携带 Cookie，CORS 与 CSRF 配置面更大。

### D3 异步任务用数据库任务表加独立 worker，幂等键与唯一约束保证"只产生一份结果"

| 任务 | 表 | 幂等键与约束 | 认领方式 |
| --- | --- | --- | --- |
| 讲义索引 | `MaterialIndexTask` | `unique(course, requested_by, request_key)` + `payload_hash` 比对；`one_active_material_index` 部分唯一 | 事务内锁定课程行与任务行，租约到期可重新认领，旧令牌不能发布 |
| 作业提交受理 | `SubmissionVersion`（`processing_status`） | `unique(submission, submission_key)`（键非空时） | `UPDATE … WHERE processing_status=pending OR (running AND 开始超过 3 分钟)` 条件更新，影响行数为 0 则放弃 |
| 作业 AI 草稿、错题讲解 | `CourseworkTask` | `unique(course, creator, request_key)`；同版本同类型仅一个 queued/running | 租约与条件更新，取消后迟到结果不能覆盖终态 |

事务边界：

- 讲义上传：`atomic{ 锁课程行 → 复核教师身份 → 按键查旧任务（内容哈希不同返回 409）→ 存文件 → 建 Material → 入队 }`；任意异常在事务外补偿删除已写文件。模型/Embedding 调用不在事务内，写回时用短事务重新校验租约。
- 作业提交：`atomic{ 锁 Submission 行 → 按键查重（内容不同 409）→ 截止校验 → 存附件 → 建版本(pending) }`；异常删除已写附件。
- 提交成功只表示"已受理并检查附件可用"，正式分数由教师复核发布。

备选方案：Celery + Redis/RabbitMQ 被放弃，理由是多一个有状态组件、需要单独的持久化与监控，而任务量在课程规模下由 PostgreSQL 行锁足以承载；同步批改被放弃，因为模型调用耗时不可控，会拖慢提交接口并在超时时丢失提交。

### D4 异步三判据的验证方式

| 判据 | 机制 | 验证 |
| --- | --- | --- |
| 停消费者后提交仍 202，任务 pending | 提交接口只写 pending 行，不调用 worker | `core.test_homework` 的任务生命周期用例（未运行 worker 时断言 pending）；整机演练 `docker compose stop coursework-worker` 后提交 |
| 恢复后继续 | worker 轮询 `pending` 行（2 秒间隔），租约过期的 `running` 行可重领 | 同一用例的 `scan_submissions` 之后断言 succeeded 与起止时间 |
| 重复投递只产生一份结果 | 唯一约束 + 条件更新 | 同键重放返回同一 `task_id`（200）；二次 `scan_submissions` 返回 0；`audit` 仅一条 `submission.process` |
| 接口 P95 不随批改耗时增长 | 提交接口不依赖批改；AI 批改是教师发起的独立任务 | 尚无对比压测；见 tasks 1.8 |

### D5 审计在中间件记录全部 `/api/` 请求，业务动作另记

`audit.RequestAuditMiddleware` 对每个 `/api/` 请求写一行 `AuditEvent`，包含 401/403/404 等被拒绝请求；业务代码对索引、批改、MCP、模型调用等动作追加行。只存元数据，不存请求体、请求头和模型正文。七列与字段的对应：

| 要求的列 | `AuditEvent` 字段 | 说明 |
| --- | --- | --- |
| 操作人 | `actor_id` | 匿名请求为 NULL |
| 时间 | `created_at` | 服务端写入 |
| 类型 | `action` | HTTP 请求为 `<方法> <路由模板>`，业务事件为 `index.queued`、`model.call` 等 |
| 对象 | `object_ref`（另有 `course_id`） | URL 中的整型 ID 序列化 |
| 结果状态 | `status` | HTTP 状态码或任务终态 |
| 技能标识 | `skill_id` | 仅技能调用相关行填写，其余为空 |
| 用量与耗时 | `tokens`、`duration_ms` | `tokens` 仅模型调用行有值，其余为 NULL |

另有 `request_id`，与响应头 `X-Request-ID` 一致，用于把受理请求和后台终态关联。备选"只在业务代码里手写审计"被放弃：会漏掉被拒绝请求；引入 django-simple-history 之类的模型历史库被放弃：它记录字段变更而不是访问事件。

### D6 模型密钥只在服务端，默认 mock

`MODEL_PROVIDER` 默认 `mock`，真实模型通过环境变量配置，`.env` 被 `.gitignore` 排除，也不在任何镜像构建上下文内（构建上下文是 `./backend`、`./frontend` 等子目录）。无效的真实配置显式失败，不悄悄回退到 mock（`core.test_model_protocols`）。备选"浏览器直连模型"被放弃，会暴露密钥。

### D7 MCP 一律先确认再执行

本地没有可信的"只读/有副作用"分类，所有 MCP 调用先写入所有者私有的待确认记录（5 分钟有效），流式对话在首个待确认调用后暂停；确认只接受动作，不接受覆盖参数；消费确认在短事务内加锁，RPC 在事务外。备选"白名单工具免确认"被放弃，理由是工具定义来自可配置的服务器，白名单无法随定义变化而失效。

### D8 技能运行监控在站内实现

模型调用、HTTP 耗时和队列采样存原始行，查询时按结束时间分桶计算百分位，不对 P95 再平均。告警为持续观察状态机（默认连续异常 120 秒触发、连续正常 120 秒恢复，采样间隔超过 90 秒则重新观察）。备选 Prometheus + Grafana 被放弃：需要新增容器，且指标要按课程与角色限制可见性，应用内实现更直接。

### D9 部署分三层

本地：`python scripts/setup_local.py` 生成随机 `.env` 后 `docker compose up -d`。公网（当前使用）：`make tunnel` 调 `scripts/tunnel.sh`，用 Cloudflare Quick Tunnel 把本机 `http://localhost:5174` 暴露为 `https://*.trycloudflare.com`，HTTPS 由 Cloudflare 终止，`.env` 的 `ALLOWED_HOSTS` 需含 `.trycloudflare.com`；`frontend/nginx.conf` 对带 `Cf-Connecting-Ip` 头的 `/admin/` 请求返回 404，后台只能从本机访问；证据见 [reports/public-deployment.md](../../../../reports/public-deployment.md)。备选（未使用）：`deploy/compose.production.yml` 叠加覆盖（仅边缘代理发布 80/443、Cookie 安全、可信 TLS 代理头）加 `deploy/Caddyfile` 做带域名的 HTTPS；无公网时用 `deploy/compose.rehearsal.yml` 与本地 CA 预演（`scripts/rehearse_https.py`）。

备选方案：租用服务器加域名走 Caddy。本学期没有服务器与域名，放弃，保留配置与预演；Kubernetes 被放弃：三人小组与单机场景下运维成本过高；Cloudflare 命名隧道需要域名，放弃。

### D10 统一错误体，外班不可探测

所有 `/api/` 错误只输出 `{"error": "<固定中文>"}`。`backend/core/errors.py` 提供：DRF `exception_handler`（把 `NotAuthenticated`、`ParseError`、`MethodNotAllowed` 等转为固定中文，`NotFound` 默认文案转为 `资源不存在或无权访问`，不再输出 `detail`）、`not_found()` 与 `not_found_json()`（给 DRF 视图与普通 Django 视图用同一 404 体）、`api_not_found` 与 `api_server_error`（`/api/` 下未匹配路径、非整数路径参数与未捕获异常返回 JSON，非 `/api/` 路径保持 Django 默认页）。非成员 404、成员角色不够 403、同课程非所有者 403 的划分见 SEC-005。前端 `frontend/src/api.ts` 读取 `error` 字段并对旧的 `detail` 体兼容。`frontend/nginx.conf` 设 `server_tokens off`，400、413、414、502–504 返回 JSON。

备选方案：在中间件里按状态码统一改写响应体。放弃原因：中间件看不到异常是哪类，改写会把 403 与 404 的语义抹平；保留各视图原有文案同样放弃：英文默认文案与模型类名会泄露实现。

## Risks / Trade-offs

| 风险 | 现状 | 处置 |
| --- | --- | --- |
| 后端镜像为单阶段构建，以 root 运行 | `backend/Dockerfile` 无多阶段、无 `USER` | 现状如实记录；不做多阶段与非 root，已从 DLV-004 移出（见 proposal 的 Non-goals） |
| 后端镜像包含全部源码与测试 | Python 应用必须带源码；前端镜像是多阶段，仅含 `dist` | 课程"镜像无源码"只能对前端成立；在 DLV-004 中按"无密钥"判定，源码项记为已知偏差 |
| `sandbox-runner` 挂载 `/var/run/docker.sock` | `docker-compose.yml` | 仅供本地与受控部署；生产暴露前需改为受限执行方案，记入 Open Questions |
| CI 配置存在但远端尚无成功运行 | 仓库已于 2026-12-08 转到新账号，转移前的运行均因账号账单锁定失败，转移后尚无运行，见 [流水线记录](../../../../reports/pipeline.md) | tasks 4.7 未勾选；各步骤已在本机逐步跑过 |（2026-12-09 更新：远端 CI 已在 PR #10 与 main 上成功运行 4 次，tasks 4.7 已勾选，见 reports/pipeline.md。）
| main 分支保护未启用 | 需仓库所有者在 Settings → Branches 设置必需状态检查 | tasks 4.8 未勾选 |（2026-12-09 更新：分支保护已由所有者启用，规则项未入库，tasks 4.8 按所有者陈述勾选。）
| 公网地址不固定、依赖本机运行 | Quick Tunnel 无账号，`cloudflared` 重启后地址变化；关机或断网即不可用；隧道访客在后端看来来源相同，限流计数共用；注册验证码发本机 Mailpit，公网访客只能用演示账号；模型为 mock | 仅作演示用途；固定地址需域名与命名隧道，或改用 Caddy 备选方案（D9）；见 reports/public-deployment.md |
| 外班 404 与 403 的划分依赖每个视图正确调用成员判定 | 新增接口若漏用 `require_member` 或手写 403，会重新泄露存在性 | `core.test_error_contract` 以端点清单逐条对照存在与不存在的对象；新增接口须加入该清单 |
| 异步受理的"成功"只代表附件可用 | `process_submission` 不调用模型 | 在 FND-004 场景中明确，避免被误读为已批改 |
| 单机 PostgreSQL，无副本 | 备份靠 `scripts/rehearse_recovery.py` 演练 | 不承诺 RPO/RTO/容量指标（见 proposal 的 Non-goals）；DLV-002 只约束对照压测与恢复演练 |

## Migration Plan

底座与审计表在迁移 0001–0009；FND-003 的课程助手配置为 0016；索引任务 0017（旧资料无任务时显示"尚未建立索引"，不回填）；作业 AI 任务 0018；技能监控 0019、检索索引 0020（`AddIndexConcurrently`，非原子迁移，中断可能留下无效索引，需手工 `DROP INDEX CONCURRENTLY` 后重试）；MCP 确认 0021；耗时 0022；持续告警 0024；提交异步受理 0033–0034（保留原行与成绩，旧行 `processing_status` 为 NULL）。

回滚：迁移前用 `scripts/rehearse_recovery.py` 或 `pg_dump` 备份，在独立内部网络恢复验证后再升级；需要回退时 `docker compose run --rm --no-deps backend python manage.py migrate core <上一编号>`。回滚不得删除学生已提交的记录和文件。

## Open Questions

- 谁在 GitHub 启用 main 的必需状态检查，并触发转移后的第一次 CI 运行（DLV-003）。
- 是否需要固定的公网地址（域名与命名隧道，或 Caddy 方案）；当前 Quick Tunnel 地址会变。
- `sandbox-runner` 是否替换 docker.sock 方案。
