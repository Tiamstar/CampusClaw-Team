## Why

攻击者可以对登录接口无限次试密码、对验证码接口无限次触发发信；学生通过成员列表能看到全班同学的邮箱；只读的助手配置请求会创建业务记录；恶意或失控的 MCP 服务可以用超长响应或持续滴流拖垮后端。另一方面，教师和学生在聊天里看到的数学回复是 LaTeX 原文，无法直接阅读。

## What Changes

- 认证限流：登录按 IP 每分钟 20 次、按规范化邮箱每 15 分钟 10 次；验证码按 IP、按邮箱每小时各 10 次（匿名与已登录用户都受限）。计数存共享数据库、行锁保护、键为身份的 HMAC，超限返回 429 与 `Retry-After`。
- 助手配置 GET 只读（无记录时返回内存默认值），PUT 才持久化；成员列表只对任课教师返回邮箱。
- MCP 响应：解码后累计字节上限 3 MiB（超限即停止读取）；整个 `tools/call` 限时 55 秒，其他 RPC 15 秒。
- 聊天、历史回复与技能说明共用的 Markdown 渲染增加本地 KaTeX，支持 `$…$`、`$$…$$`、`\(…\)`、`\[…\]`，错误或未闭合公式安全降级。

## Non-goals

- 不引入 Redis 或外部限流服务；限流只用现有 PostgreSQL。
- 不做账号锁定、验证码图形挑战或设备指纹。
- 不改变 JWT 令牌有效期与刷新规则。
- 不限制 MCP 工具的业务调用次数（调用确认见 `establish-course-foundation` 的 AI-005）。
- 不做公式编辑器，不上传公式到第三方渲染服务。
- 不改动作业、成绩、附件数据，也不涉及 E1 至 E7 扩展能力。
- 本学期未实现，已移出：无（逐条对照代码后，SM-001 至 SM-004 的 Requirement 与 Scenario 均已实现，其中 3 项缺自动化测试或视口验证，见 `tasks.md` 的“补测试”与“补验证”任务）。

## Capabilities

### New Capabilities

- `security-hardening`：认证限流、只读配置与成员隐私、MCP 响应上限（SM-001 至 SM-003）。
- `math-display`：聊天与历史回复中的安全数学公式展示（SM-004）。

### Modified Capabilities

无。SM-001 至 SM-003 补强 `establish-course-foundation` 的 SEC-001（隔离与最小权限）和 AI-001（模型调用），不改变其要求；SM-002 中配置的写权限以 FND-003 为准。

## Impact

- 代码：`backend/core/auth_throttle.py`、`views.py`（`@throttle_classes`）、`platform_views.py`、`mcp_client.py`；`frontend/src/mathMarkdown.ts`、`htmlArtifacts.ts`、`math.css`。
- 接口：`/api/auth/login/`、`/api/auth/code/` 增加 429；`GET/PUT /api/courses/{id}/assistant/`；`GET /api/courses/{id}/members/` 学生响应移除 `email`。
- 数据：迁移 `0009_authratelimit` 新增 `AuthRateLimit` 表，不改教学记录。
- 配置：`AUTH_RATE_LIMITS`（`campus/settings.py`）、`AUTH_TRUST_PROXY_IP`（默认 0，Compose 设为 1）。
- 风险：`AUTH_TRUST_PROXY_IP=1` 时 IP 来自 `X-Real-IP`，后端端口不能直接暴露公网；每次认证请求都会清理过期计数，规模大时清理成本未单独压测。
