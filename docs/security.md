# 安全：威胁、控制与验证

写给评审者和要改动权限、鉴权、审计、渲染代码的开发者：列出平台防什么、控制点在哪段代码、怎么验证，并把审计中发现的实现不一致写在"已知限制"。课程第 9 课的安全要点按"控制 — 实现位置 — 验证方式"逐条落实在本文。

## 控制总表

| 控制 | 实现位置 | 验证方式 |
| --- | --- | --- |
| 关卡 1：未登录 401 | `REST_FRAMEWORK` 默认权限 `IsAuthenticated` + SimpleJWT（`campus/settings.py`）；只有 `csrf/`、`auth/code/`、`auth/register/`、`auth/login/`、`auth/reset/`、`auth/refresh/` 和 `health/` 不要求登录 | `core.test_baseline_security.test_anonymous_request_is_denied_and_audited` |
| 关卡 2：角色不符 403 | 视图内 `Membership.role` 判定（`errors.require_member`、`platform_views.assistant_config`、`coursework_views`）；写操作在事务内再查一次教师身份。同课程内非所有者（他人答卷、他人提交文件、他人复习计划）也是 403，同班本来就能看到这些对象存在 | `test_baseline_security`（学生发布作业 403 且写审计）、`test_course_assistant`、`test_coursework`（撤权后不能发布草稿） |
| 关卡 3：对象不存在或不可见 404 | 非课程成员按 ID 访问课程级与资源级接口一律 404，响应体固定为 `{"error":"资源不存在或无权访问"}`，与不存在的 ID 完全相同；撤权后同理。整数 ID 连续，若 403 与 404 不同，外班账号可以枚举出哪些 ID 存在。实现 `backend/core/errors.py`（`require_member`、`exception_handler`） | `core.test_error_contract`（每个对象类型各探一次真实对象与不存在的 ID，比较状态码与响应体）、`test_index_tasks`、`test_tool_confirmation`、`test_platform` |
| 关卡 4：数据层限定班级 | 查询带 `course_id`；检索 SQL 带 `material.course_id=%s`；文件下载统一走 `file_access.authorized_file` | `test_keyword_index.test_same_match_never_leaks_other_course_or_unready_source`、`test_graph`、`test_learning`、`tests.py` 跨班用例 |
| 错误体 | 所有 `/api/` 错误只输出 `error`，文案固定中文；DRF 默认英文文案、模型名、异常原文不外露；`/api/` 的 404、500 返回 JSON；nginx `server_tokens off`，414、400、413、502–504 返回 JSON | `core.test_error_contract`、`frontend/tests/apiError.test.ts`；nginx 部分无自动用例，用 `nginx -t` 和 curl 手工验证 |
| 班级隔离 | Course 是隔离边界，`Membership(course, user, role)` 有唯一约束；列表与按 ID 访问都在服务端校验，前端隐藏不构成控制 | 同上；[reports/risk-authz.md](../reports/risk-authz.md) 有可复跑命令 |
| 撤权后不再执行 | 助手流式输出、工具执行、索引与批改任务在每个检查点重查成员、启用状态、配置版本 | `test_baseline_security.ToolReauthorizationTests`、`test_index_tasks.test_revoke_teacher_before_claim_or_during_external_work` |
| 登录与验证码限流 | `core/auth_throttle.py`，计数存 `core_authratelimit`（`select_for_update` 行锁），键为带服务密钥的 HMAC | `core.test_security_math`（含多线程并发共享同一额度） |
| 七列审计 | `core/audit.py`：`RequestAuditMiddleware` 记录每个 `/api/` 请求，含 401/403；业务层另记 `tool.invoke`、`mcp.*`、`forum.*`、`coursework.*`、`assistant.configure` 等 | `test_baseline_security`（拒绝请求有操作人、请求号、无正文）、`core.test_sec08`；字段对应见下节 |
| 密钥 | 只在服务端环境变量；弱 `DJANGO_SECRET_KEY` 启动即失败；`.env` 已被 Git 忽略；MCP 令牌只存变量名 | `make check-security`（gitleaks 扫 Git 历史与工作区）；`scripts/check.py` 逻辑 |
| SQL 注入 | ORM 参数化；检索用 `%s` 占位的原生 SQL；论坛搜索和资料检索的子串兜底中 `%`、`_` 按字面匹配；检索参数含 NUL 字符返回 400 | `test_baseline_security.test_sql_injection_in_search_does_not_expand_scope`、`test_nonempty_forum_sql_queries_match_only_literal_values` |
| XSS：Markdown | Marked 的 `html` 渲染器把原始 HTML 转义，结果再过 DOMPurify（`frontend/src/htmlArtifacts.ts` 的 `renderMarkdown`） | `frontend/tests/htmlArtifacts.test.ts`、`mathMarkdown.test.ts` |
| XSS：KaTeX | `trust:false`、`maxExpand:500`、`maxSize:20`；单个公式超过 20000 字符按原文显示（`frontend/src/mathMarkdown.ts`）；字体与脚本随前端打包，不请求第三方 | `frontend/tests/mathMarkdown.test.ts` |
| XSS：HTML 预览 iframe | 模型生成的 HTML 只放进 `<iframe sandbox="allow-scripts" srcdoc>`，无 `allow-same-origin`，文档头注入 CSP（`connect-src/frame-src/object-src/form-action 'none'`）与 `no-referrer`；文件预览的 iframe 为 `sandbox=""`（`HtmlPreview.vue`、`FilePreview.vue`） | `frontend/tests/htmlArtifacts.test.ts`；浏览器内行为只有人工核对 |
| CSRF | API 只认 `Authorization: Bearer`，Cookie 中的 JWT 不能授权写入；Django 后台启用 `CsrfViewMiddleware`；`CORS_ALLOWED_ORIGINS` 同时作 `CSRF_TRUSTED_ORIGINS` | `test_cookie_jwt_cannot_authorize_api_writes`、`test_admin_csrf_valid_invalid_and_foreign_origin_controls` |
| 会话 | access 5 分钟、refresh 7 天、轮换并加入黑名单；前端只把 refresh 放在 `sessionStorage` | 无专项用例；配置在 `settings.SIMPLE_JWT`，前端见 `frontend/src/auth.ts` |
| MCP 上限 | 响应累计 3 MiB、`tools/call` 55 秒、其他 RPC 15 秒；课程数据 MCP 请求体 64 KiB；外部地址须在 `MCP_ALLOWED_HOSTS`；所有工具调用一次性确认 | `core.test_security_math`、`core.test_tool_confirmation`；规则见 [features/mcp.md](features/mcp.md) |
| 沙箱执行 | `sandbox_runner` 固定 API，临时容器：`cap_drop ALL`、只读根、`no-new-privileges`、非 root 用户 65534、内存与进程数上限、35 秒超时、默认断网；令牌用 `compare_digest` | 容器参数见 `sandbox_runner/server.py`；`make up` 后的冒烟 `python scripts/smoke.py --sandbox` |
| 依赖 | `requirements.lock` 四份、`package-lock.json`；`pip-audit` 与 `npm audit` 高危门槛 | `make check-security` |
| 传输 | 生产覆盖：Caddy 终止 TLS，`SECURE_SSL_REDIRECT`、安全 Cookie、HSTS 86400 秒 | `scripts/rehearse_https.py`，见 [deployment.md](deployment.md) |

### 复跑命令

```bash
# 安全相关后端用例（先 make prepare 启动 db）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend \
  python manage.py test core.test_baseline_security core.test_security_math core.test_sec08 core.test_tool_confirmation --noinput

# 前端渲染安全
cd frontend && npx vitest run tests/htmlArtifacts.test.ts tests/mathMarkdown.test.ts

# 密钥与依赖
make check-security
```

## 认证与限流

| 场景 | 维度与额度 | 超限 |
| --- | --- | --- |
| 登录 `auth/login/` | 每 IP 每 60 秒 20 次；每规范化邮箱每 900 秒 10 次 | 429 + `Retry-After` |
| 验证码 `auth/code/` | 每 IP、每邮箱各每 3600 秒 10 次（匿名和已登录均适用）；另保留 60 秒发信间隔 | 同上 |

额度写在 `settings.AUTH_RATE_LIMITS`。计数放共享的 PostgreSQL 而不是进程内存，是因为 backend 有多个 gunicorn worker，进程内计数会各算各的；没有再引入 Redis，少一个有状态组件。键是 `salted_hmac` 的结果，库里不存原始 IP 或邮箱。过期计数在后续认证请求中顺带清理。

IP 来源：`AUTH_TRUST_PROXY_IP=1` 时读 `X-Real-IP`，只适用于配套 Nginx（或生产 Caddy）覆盖该头、且后端端口不对外的拓扑；直接运行 Django 默认不信任客户端头。多一层 CDN 或代理时必须重新配置可信来源，不得透传用户头。经 Cloudflare 隧道访问时的影响见下节。

## 审计

`AuditEvent` 只存元数据，不存请求体、请求头和模型文本。字段与课程要求的七列对应如下。

| 课程要求 | `AuditEvent` 字段 | 说明 |
| --- | --- | --- |
| 操作人 | `actor_id` | 匿名请求为 null |
| 时间 | `created_at` | 带索引 |
| 类型 | `action` | HTTP 请求为 `<方法> <路由模板>`；业务事件为 `tool.invoke`、`mcp.<工具>`、`grade.write.denied`、`assistant.configure` 等 |
| 对象 | `object_ref`（另有 `course_id`） | URL 中解析出的整型 ID 的 JSON；业务事件为对象标识 |
| 结果状态 | `status` | HTTP 状态码字符串，或 `ok`/`denied`/`invalid`/`queued` 等 |
| 技能标识 | `skill_id` | 模型调用与课程任务填写，其余为空 |
| 用量与耗时 | `tokens`、`duration_ms` | `tokens` 仅在网关完整上报时填写，未知为 null，不补 0；中间件的 `duration_ms` 只量到响应头，流式响应的完整耗时在 `RequestMetric`，见 [features/observability.md](features/observability.md) |

此外有 `request_id`（同时回写响应头 `X-Request-ID`，用于串联日志）。共 10 个存储字段，覆盖课程七列。被拒请求同样记录。写库失败时降级为一行 JSON 日志（`audit_persisted:false`），不阻断业务。

读取：教师 `GET /api/courses/{id}/audit-events/`（`limit` 1–100、`before` 游标，非成员 404，学生 403）；运维 `python manage.py audit_events --actor <ID> --skill <技能> --minutes <1-10080> --limit <1-1000>`。

## 公网隧道（Cloudflare）

用 `make tunnel` 公网访问本机服务的方法见 [deployment.md](deployment.md#公网访问cloudflare-隧道)，实测输出见 [reports/public-deployment.md](../reports/public-deployment.md)。隧道带来的安全相关事实：

- 暴露面：`cloudflared` 只转发 `http://localhost:5174`（Nginx）。数据库、后端、Mailpit、MCP 工具服务的宿主端口只绑定 `127.0.0.1`，`sandbox-runner` 不发布端口，公网无法直接访问。
- `/admin/` 封锁：经隧道的请求带 `Cf-Connecting-Ip` 头，`frontend/nginx.conf` 的 `location /admin/` 对带该头的请求直接返回 404。伪造该头只会让自己被拒。后台只能从本机 `http://localhost:5174/admin/` 访问。
- 限流来源：`frontend/nginx.conf` 把 `X-Real-IP` 设为 `Cf-Connecting-Ip`（没有该头时用 TCP 对端地址），隧道访客按各自的真实地址计数，一个访客刷登录不会占满别人的 IP 额度。可以这样信任该头，是因为宿主端口 5174 只绑定 `127.0.0.1`，远程只能经隧道进入，而 Cloudflare 边缘会拒绝访客自带的 `Cf-Connecting-Ip`：2026-12-08 实测带该头的请求经隧道返回 Cloudflare 的 403，到不了 Nginx。若以后把 5174 直接暴露给其他网络，必须先删掉这条 `map`，否则客户端可以伪造来源地址绕过 IP 限流。邮箱维度（每邮箱 15 分钟 10 次）不受影响，知道账号邮箱的人仍可短时间锁住该账号的登录。
- 注册验证码发到本机 Mailpit，公网访客收不到，只能使用提供的演示账号。
- 服务在本机运行，`sandbox-runner` 挂载的 `docker.sock` 就在这台机器上，见下节。

## 沙箱执行与 docker.sock

`sandbox-runner` 容器挂载宿主 `/var/run/docker.sock` 并以 root 运行，能创建任意容器，等价于宿主 root。这是"让平台运行学生可见的技能脚本和浏览器工具"的代价，备选方案是 gVisor/Firecracker 等隔离运行时，当前没有采用。已有的缓解：

- 接口窄：只有 `POST /execute`，调用方不能传 Docker 选项、挂载点或镜像名，镜像固定为 `campusclaw-sandbox:local`。
- 调用须带 `SANDBOX_TOKEN`；runner 只在内部 Compose 网络监听，没有发布宿主端口。
- 临时容器：非 root（65534）、`cap_drop ALL`、`no-new-privileges`、只读根文件系统、`/tmp` 为 `noexec` tmpfs 128 MB、内存 512 MB（浏览器 1 GB）、进程数 128（浏览器 512）、35 秒强杀、同时最多 2 个。
- 脚本模式断网；浏览器模式联网，但只放行解析结果全为公网地址的 URL，并对页面内每个请求重复检查。
- 部署文档要求使用专用主机，不与敏感系统混放，见 [deployment.md](deployment.md)。

## 已知限制

| 限制 | 位置与影响 |
| --- | --- |
| 成员查询 helper 有多份实现 | `errors.require_member`（`forum_views.access` 是它的包装，`views`、`assignment_views`、`dashboard_views` 直接用）、`coursework_views.access`、`agent_runtime.require_course_member`、`views.member`（返回 None 而不抛异常），以及 `audit_views`、`telemetry_views`、`index_views`、`file_access` 内联的 `Membership.objects.filter`。非成员都是 404，但只有 `coursework_views.access` 和 `content_service` 检查 `user__is_active`。请求入口的 JWT 认证会拒绝停用账号，差异只在长流程（流式输出、后台任务）中途账号被停用时才可能暴露 |
| 隧道访客共用限流额度 | 见上文“公网隧道”：IP 维度额度由所有公网访客共用 |
| SQL/XSS/CSRF 固定反例未进 `make check` | `apitest/cases/security-negative.json` 目前由人工命令 `verify_security_negative` 使用（需两个真实账号）；`make check` 中与之重叠的只有 `test_baseline_security` 的 SQL、后台 CSRF 断言和前端 DOMPurify/KaTeX 测试 |
| 沙箱：docker.sock 与 root | 见上节；runner 被攻破即宿主被攻破 |
| 浏览器模式的 DNS 重绑定窗口 | 地址校验与 Chromium 实际连接之间有时间差 |
| 后端、MCP、runner 镜像以 root 运行，后两者无 `.dockerignore` | 后端镜像 `COPY . .` 含测试与 `verify_*` 命令 |
| `AUTH_TRUST_PROXY_IP` 默认 1 | 后端端口发布在 `127.0.0.1:8001`；本机其他进程直连该端口可伪造 `X-Real-IP` 绕过 IP 维度限流（邮箱维度仍有效） |
| 限流清理放在认证请求里 | 每次登录/验证码请求都会删除过期行，规模大时需另测成本 |
| `CORS_ALLOW_CREDENTIALS=True`、`CSRF_COOKIE_HTTPONLY=False` | SPA 读取 CSRF Cookie 的需要；API 写入不依赖 Cookie，后台页面依赖 |
| `npm audit` 只拦 high 及以上 | moderate 级提示不拦截；强制升级可能破坏构建，未做 |
