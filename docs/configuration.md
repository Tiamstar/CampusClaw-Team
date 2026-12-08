# 配置：环境变量与模型接入

写给部署和调试环境的人：列出每个环境变量的默认值、作用和何时必须设置，并说明怎样接入 OpenAI 或 Anthropic 协议的模型网关。

配置来源只有一个：仓库根目录的 `.env`（Compose 读取）。`python scripts/setup_local.py` 从 `.env.example` 生成，并为四个密钥写入随机值；文件已存在时不覆盖。`.env` 被 Git 忽略，示例文件不含任何真实凭据。改完 `.env` 要重建用到它的容器（`docker compose up -d --no-deps backend exam-worker forum-worker index-worker coursework-worker skill-monitor`），只重启进程不会加载新值。不要把 `docker compose config` 的完整输出贴到日志或 Issue，其中含密钥。

## 环境变量

"必填"指本地一键启动之外，何时需要自己改。

| 变量 | 默认 | 作用 | 何时必填 |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | 空（`setup_local.py` 生成） | Django 签名密钥，少于 50 字符或以 `replace-` 等占位前缀开头则启动失败 | 总是；生产用独立随机值 |
| `DJANGO_DEBUG` | `0` | 设为 `1` 开启调试 | 仅本地排错 |
| `POSTGRES_DB` / `POSTGRES_USER` | `campus` | 数据库名、角色 | 一般不改 |
| `POSTGRES_PASSWORD` | 空（生成） | 数据库口令，Compose 缺失时拒绝启动 | 总是 |
| `POSTGRES_HOST` | Compose 中为 `db` | 未设置时后端退回 SQLite（仅本机单元调试） | 容器外运行后端时 |
| `POSTGRES_PORT` | `5432` | 容器内端口 | 外部数据库时 |
| `EMAIL_HOST` / `EMAIL_PORT` | `mailpit` / `1025` | SMTP 地址；默认是本地 Mailpit，不真发 | 需要真实邮件时 |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | 空 | SMTP 账号与授权码 | 同上 |
| `EMAIL_USE_TLS` / `EMAIL_USE_SSL` | `0` / `0` | 设为 `1` 启用 | 同上，按服务商要求 |
| `DEFAULT_FROM_EMAIL` | `CampusClaw <no-reply@campusclaw.local>` | 发件人 | 真实邮件时 |
| `MODEL_PROVIDER` | `mock` | 模型协议：`mock`、`openai`、`anthropic`（见下节） | 接真实模型时 |
| `MODEL_API_BASE` | 空 | 网关根地址 | 接真实模型时 |
| `MODEL_API_KEY` | 空 | 网关密钥 | 接真实模型时 |
| `MODEL_NAME` | 空 | 精确的模型 ID；真实协议下为空直接报错 | 接真实模型时 |
| `ANTHROPIC_API_KEY` | 空 | Anthropic 协议优先使用，空则退回 `MODEL_API_KEY` | 用 Anthropic 协议时 |
| `EMBEDDING_BASE_URL`（别名 `EMBEDDING_API_BASE`） | 空 | Embedding 服务根地址，请求 `<base>/embeddings` | 真实模型提供方时必填；`MODEL_PROVIDER=mock` 且三项都空时用哈希向量，讲义照常可建索引，见 [materials.md](features/materials.md#嵌入mock-与真实提供方) |
| `EMBEDDING_API_KEY` | 空，退回 `MODEL_API_KEY` | Embedding 密钥 | 同上 |
| `EMBEDDING_MODEL` | 空 | Embedding 模型 ID | 同上 |
| `EMBEDDING_DIM`（别名 `EMBEDDING_DIMENSIONS`） | `2048` | 期望维度；返回维度不符则该次索引失败。数据库列固定为 2048 维（`KnowledgeChunk.embedding`），换维度需要迁移 | 一般不改 |
| `MCP_ALLOWED_HOSTS` | Compose 中 `campus-tools` | 允许登记的 MCP 服务主机名，逗号分隔 | 接外部 MCP 服务时 |
| `MCP_CAMPUS_TOKEN` | 空（生成） | 平台共享工具服务的令牌 | 总是；公网部署时更换 |
| `SANDBOX_TOKEN` | 空（生成） | 后端、工具服务与执行代理共享的令牌 | 总是 |
| `SANDBOX_URL` | `http://sandbox-runner:8200` | 执行代理地址 | 一般不改 |
| `APP_PORT` / `API_PORT` / `DB_PORT` | `5174` / `8001` / `5434` | 宿主机映射端口，只绑定 `127.0.0.1` | 端口冲突时 |
| `MAIL_PORT` / `SMTP_PORT` / `MCP_PORT` | `8026` / `1026` / `8101` | Mailpit 网页、Mailpit SMTP、工具服务 | 端口冲突时 |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` | Django Host 白名单；开头的点匹配所有子域 | 用其他域名访问时；用 Cloudflare 隧道公网访问时加 `.trycloudflare.com`，见 [deployment.md](deployment.md#公网访问cloudflare-隧道) |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5174,http://127.0.0.1:5174` | 允许的浏览器来源，同时作 CSRF 受信来源 | 改端口或域名时 |
| `COOKIE_SECURE` | `0` | 设为 `1` 时 CSRF/会话 Cookie 仅走 HTTPS | HTTPS 部署 |
| `AUTH_TRUST_PROXY_IP` | `1` | 登录限流是否读 `X-Real-IP`；仅在代理覆盖该头且后端端口不对外时安全。隧道部署时该头取 `Cf-Connecting-Ip`，见 security.md | 多一层代理时改 `0` 或重配 |
| `DJANGO_TRUST_PROXY_TLS` | `0` | 信任 `X-Forwarded-Proto`，由生产覆盖设为 `1` | 仅生产覆盖 |
| `DJANGO_HTTPS_ONLY` | `0` | HTTP 跳转 HTTPS（健康检查路径豁免） | 仅生产覆盖 |
| `DJANGO_HSTS_SECONDS` | `0` | HSTS 有效期，生产覆盖为 `86400`，不含 includeSubDomains/preload | 仅生产覆盖 |
| `MEDIA_ROOT` | Compose 中 `/app/media` | 上传文件目录（卷 `uploads`） | 一般不改 |
| `COMPOSE_PROJECT_NAME` | `campusclaw-team` | 决定后端镜像名与卷前缀；演练必须用新名称 | 做 HTTPS 或恢复演练时 |
| `PUBLIC_HOST` | 无 | 生产域名（仅 DNS 主机名） | 仅生产，`setup_production.py` 写入 |
| `ACME_EMAIL` | 无 | Caddy 申请证书的联系邮箱 | 仅生产，同上 |
| `ACCEPTANCE_FIXTURE_PASSWORD` | 无 | `seed_acceptance` 导入夹具账号的口令，须通过 Django 口令校验，不会打印 | 导入验收夹具时 |
| `SKILL_ALERT_FOR_SECONDS` / `SKILL_ALERT_RECOVERY_SECONDS` / `SKILL_ALERT_MAX_GAP_SECONDS` | `120` / `120` / `90` | 持续告警，见下表 | 想调整告警灵敏度时 |

## 模型协议

`MODEL_PROVIDER` 表示线协议，不是厂商名，只接受 `mock`、`openai`、`anthropic`。真实协议必须同时设置精确的 `MODEL_NAME`；协议名拼错或缺少模型会直接报错，不会退回演示模式假装成功。`mock` 返回固定的演示文字、不发网络请求。

HTTP 请求和后台任务（批改、错题讲解、解题引导、论坛草稿、题库识别）使用同一份模型配置；没有按课程或任务分开存凭据的机制。聊天模型与 Embedding 配置互相独立，换聊天模型不会重建已有索引。

### OpenAI 兼容

```dotenv
MODEL_PROVIDER=openai
MODEL_API_BASE=https://your-gateway.example/v1
MODEL_NAME=your-model-id
MODEL_API_KEY=replace-locally
```

根地址和以 `/v1` 结尾的地址都可以，后端自动补全为 `/v1/chat/completions`；不要把 `/chat/completions` 写进去。认证为 Bearer，消息使用 OpenAI messages，图片用 `image_url`，工具用 function tools，响应按 SSE 消费。网关须自己支持这些能力：兼容接口不保证每个模型都支持视觉或工具。

### Anthropic 兼容

```dotenv
MODEL_PROVIDER=anthropic
MODEL_API_BASE=https://api.anthropic.com
MODEL_NAME=your-model-id
ANTHROPIC_API_KEY=replace-locally
```

`MODEL_API_BASE` 留空用官方根地址；根地址和以 `/v1` 结尾的地址都可以，后端避免重复拼 `/v1`，实际请求 `/v1/messages`，带 `x-api-key` 与 `anthropic-version: 2023-06-01`。密钥优先读 `ANTHROPIC_API_KEY`，为空才用 `MODEL_API_KEY`；切换服务商时清空旧的专用密钥，否则会选中旧值。适配器转换 system、base64 图片、`tool_use`/`tool_result`，按 Anthropic SSE 事件解析。

### 用量上报

流式响应末尾的 `usage` 决定令牌记录是否完整，口径见 [features/observability.md](features/observability.md)。网关不上报时用量记为未知，不会估算。

## 持续告警参数

三个变量由 `settings.py` 读入，`skill_monitor.alert_policy()` 校验。含义和状态转换见 [features/observability.md](features/observability.md)，这里只列数值。

| 变量 | 默认（秒） | 取值范围 | 含义 |
| --- | --- | --- | --- |
| `SKILL_ALERT_FOR_SECONDS` | 120 | 0–86400 | 连续异常达到该时长才触发；0 为立即判定 |
| `SKILL_ALERT_RECOVERY_SECONDS` | 120 | 0–86400 | 连续正常达到该时长才恢复 |
| `SKILL_ALERT_MAX_GAP_SECONDS` | 90 | 30–86400 | 两次评估间隔超过它，重新开始观察 |

取值必须是整数，越界或非整数时评估直接报错，不回退默认值。`skill-monitor` 每 30 秒评估一次，所以实际触发和恢复时间可能比配置晚最多约一个周期。这三个默认值是工程默认值，团队没有定义服务水平目标（SLO）。规则阈值（失败率 20%、P95 15000 ms、排队 60 秒）写在 `backend/core/skill_monitor.py` 的 `RULES`，不是环境变量。

## 如何验证

```bash
# 模型协议与根地址/`/v1` 兼容（先 make prepare）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend \
  python manage.py test core.test_model_protocols core.test_sustained_alerts --noinput

# 当前容器内读到的协议与模型名（不会打印密钥）
docker compose exec backend sh -c 'echo $MODEL_PROVIDER $MODEL_NAME'
```

## 已知限制

- Anthropic 协议的输出上限固定为 2048 token（`max_tokens`），长文可能被截断并报错；该适配器只有协议转换的单元测试，没有对 Anthropic 官方平台做过实测。
- 模型配置是应用级的，不能按课程或任务选择不同模型。
- `EMBEDDING_DIM` 只能与数据库列的 2048 维一致，换维度需要新迁移和全量重建索引。
