# 部署：本地 Compose、公网隧道、生产 HTTPS 与备份恢复

写给要启动、部署或做恢复演练的人：说明本地一键启动的服务构成和镜像源参数，用 Cloudflare 隧道公网访问的方法，备选的生产 HTTPS 覆盖（Caddy）的用法，以及备份与隔离恢复的命令。环境变量见 [configuration.md](configuration.md)，威胁与控制见 [security.md](security.md)。

**现状：公网访问已完成（2026-12-08）**，方式是 Cloudflare 隧道，把本机服务暴露为 `*.trycloudflare.com` 地址，见 [公网访问](#公网访问cloudflare-隧道) 和 [reports/public-deployment.md](../reports/public-deployment.md)。带域名与受信证书的 Caddy 生产 HTTPS 方案已写好并在本机内部 CA 上预演过，作为备选保留，本次没有使用。恢复点目标（RPO）、恢复时间目标（RTO）和容量目标没有冻结。

## 本地 Compose

### 启动

```bash
make up            # 需要 Docker Compose v2 与 Python 3（Makefile 自动选 python3 或 python）
make down          # 停止，保留数据库和上传文件卷
```

`make up` 依次执行：`scripts/setup_local.py`（生成带随机密钥的 `.env`，已存在则保留）→ 构建执行镜像 `campusclaw-sandbox:local`（`--profile build`）→ 构建其余镜像 → 拉取 `db`、`mailpit` → `up -d --wait`（健康检查最长等 180 秒）。账号与访问入口见 [README.md](../README.md)。

### 服务

| 服务 | 作用 | 宿主机端口（仅 127.0.0.1） | 健康检查 |
| --- | --- | --- | --- |
| `db` | PostgreSQL 16 + pgvector，卷 `pgdata` | `DB_PORT`（5434） | `pg_isready` |
| `mailpit` | 本地收信，验证码邮件在此查看 | `MAIL_PORT`（8026）、`SMTP_PORT`（1026） | 无 |
| `sandbox-runner` | 执行代理，挂载 `docker.sock`，见 [security.md](security.md) | 无 | 无 |
| `campus-tools` | 平台共享 MCP 工具服务 | `MCP_PORT`（8101） | 无 |
| `backend` | Django ASGI（gunicorn + uvicorn，2 worker）；启动时依次 `migrate`、`collectstatic`、`bootstrap_tools` | `API_PORT`（8001） | `/health/` |
| `frontend` | Nginx 托管 SPA，并把 `/api/`、`/admin/`、`/static/`、`/health/` 转给后端 | `APP_PORT`（5174） | `/health/` |
| `index-worker` | 资料索引任务 `process_index_tasks --loop` | 无 | `--health` |
| `exam-worker` | 试卷识别任务 `process_exam_sources --loop` | 无 | `--health` |
| `coursework-worker` | 批改、错题讲解、解题引导任务 `process_coursework_tasks --loop` | 无 | `--health` |
| `skill-monitor` | 教学技能告警评估 `monitor_teaching_skills --loop` | 无 | `--health` |
| `forum-worker` | 每 60 秒执行 5 项扫描（`scan_forum_reminders --loop`）：论坛未答复提醒、测验到期自动交卷、复习计划、学情诊断报告、图谱抽取恢复 | 无 | 无 |

各 worker 与前端依赖 `backend` 健康后才启动。`index-worker`、`exam-worker`、`coursework-worker` 内存上限 1 GB，`skill-monitor` 256 MB。各 worker 的任务语义、幂等键与恢复规则见 [architecture.md](architecture.md)；`backend` 的启动命令里含 `migrate`，所以不要多副本同时启动。

### 镜像源参数

`sandbox_image/Dockerfile` 和 `backend/Dockerfile` 声明了两个构建参数，对其中全部 `apt`、`pip` 步骤生效：

| 参数 | 默认 | 国内示例 |
| --- | --- | --- |
| `APT_MIRROR` | `deb.debian.org` | `mirrors.tuna.tsinghua.edu.cn` |
| `PIP_INDEX_URL` | `https://pypi.org/simple` | `https://pypi.tuna.tsinghua.edu.cn/simple` |

```bash
# 后端镜像
docker compose build \
  --build-arg APT_MIRROR=mirrors.tuna.tsinghua.edu.cn \
  --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple backend

# 执行镜像（体积最大，下载最慢）
docker compose --profile build build \
  --build-arg APT_MIRROR=mirrors.tuna.tsinghua.edu.cn \
  --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple sandbox-image
```

`make up MIRROR_ARGS="--build-arg APT_MIRROR=... --build-arg PIP_INDEX_URL=..."` 会把参数传给 sandbox 镜像、其余镜像和 `make prepare` 的 backend 构建；没有这两个参数的 Dockerfile（前端、MCP 服务、执行代理）会忽略它们，所以 `mcp_server`、`sandbox_runner` 的 pip 与前端的 npm ci 仍走默认源。

## 公网访问（Cloudflare 隧道）

没有服务器、域名和证书时，用 `cloudflared` 的 Quick Tunnel 把本机 `http://localhost:5174`（Nginx 前端，反代后端）映射到一个 `https://<随机名>.trycloudflare.com` 地址，Cloudflare 终止 HTTPS。2026-12-08 使用的版本是 cloudflared 2026.12.0，二进制哈希与官方发布页一致；当次地址、四步演示的输出见 [reports/public-deployment.md](../reports/public-deployment.md)。

```bash
# 1. .env 的 ALLOWED_HOSTS 加上 .trycloudflare.com（开头的点匹配所有子域），然后 make up（已启动则重新执行）
ALLOWED_HOSTS=localhost,127.0.0.1,backend,.trycloudflare.com
make up
# 2. 启动隧道并打印地址（cloudflared 须在 PATH 或 ~/.local/bin）
make tunnel
make tunnel-stop        # 停止
```

`scripts/tunnel.sh` 的行为：先检查 `http://localhost:${APP_PORT:-5174}/health/live/` 可达，没有则提示先 `make up`；已有隧道在运行则直接打印地址；日志、进程号和地址写在仓库根目录的 `.tunnel.log`、`.tunnel.pid`、`.tunnel-url`（都被 Git 忽略）。申请隧道时脚本清除 `http_proxy`、`https_proxy`、`all_proxy` 及其大写形式后直连，因为经共享 HTTP 代理出口时 Cloudflare 返回 429（本次实测）。`cloudflared` 的路径可用环境变量 `CLOUDFLARED` 指定。

访问边界：

| 项 | 行为 |
| --- | --- |
| `/admin/` | 经隧道的请求带 `Cf-Connecting-Ip` 头，`frontend/nginx.conf` 对带该头的 `/admin/` 请求返回 404；后台只能从本机 `http://localhost:5174/admin/` 访问 |
| 后端、数据库、Mailpit、MCP、执行代理 | 不经隧道暴露，端口仍只绑定 `127.0.0.1` 或不发布 |
| 限流 | 隧道访客在后端看来来源地址相同，细节见 [security.md](security.md#公网隧道cloudflare) |

验证：

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://<make tunnel 打印的地址>/health/        # 期望 200
curl -s -o /dev/null -w '%{http_code}\n' https://<make tunnel 打印的地址>/admin/         # 期望 404
```

四步演示从公网地址执行的做法见 [demo.md](demo.md)。

## 生产 HTTPS 覆盖（备选，本次未使用）

`deploy/compose.production.yml` 叠加在 `docker-compose.yml` 上，必须使用新的 Compose 项目（`campusclaw-production`），需要 Compose ≥ 2.24.4（用 `!reset` 去掉本地端口映射）。

| 变化 | 内容 |
| --- | --- |
| 端口 | `db`、`mailpit`、`campus-tools`、`backend`、`frontend` 全部不发布；只有 `caddy` 发布 80 和 443 |
| 代理 | Caddy 终止 TLS：`/api/*`、`/admin/*`、`/static/*`、`/health/*` 直接转后端，其余转前端 Nginx；覆盖 `X-Real-IP` 与 `X-Forwarded-Proto`，`flush_interval -1` 保证 SSE 不被缓冲；请求体上限 52 MB |
| 后端 | `COOKIE_SECURE=1`、`DJANGO_TRUST_PROXY_TLS=1`、`DJANGO_HTTPS_ONLY=1`、`DJANGO_HSTS_SECONDS=86400`；`ALLOWED_HOSTS` 与 `CORS_ALLOWED_ORIGINS` 由 `PUBLIC_HOST` 派生 |
| 健康检查 | `/health/`、`/health/live/` 豁免 HTTPS 跳转；数据库故障仍返回 503 |
| 重启策略 | 各服务 `unless-stopped`；证书数据在卷 `caddydata` |

信任头只适用于这个拓扑：后端端口不发布、由 Caddy 覆盖代理头。再加 CDN 或第二层代理时，必须重新配置可信代理与限流来源。

### 步骤（服务器上）

前提：专用 Linux Docker 主机；域名的 A/AAAA 记录指向该主机；防火墙放行 80/443；Caddy 能出站访问证书颁发机构；真实模型、SMTP 的出站可达。不要另外暴露 Docker socket、数据库、backend、MCP、Mailpit、上传目录和 `caddydata`。

```bash
git rev-parse HEAD                       # 记录部署的提交
python scripts/setup_production.py --host campus.your-domain.example --email ops@your-domain.example
# 用编辑器维护 .env.production：填真实 MODEL_*、EMBEDDING_*、SMTP；保留脚本生成的随机凭据
P="docker compose --env-file .env.production -p campusclaw-production -f docker-compose.yml -f deploy/compose.production.yml"
$P config --quiet
$P build backend frontend campus-tools sandbox-runner
$P --profile build build sandbox-image
$P pull --policy missing db mailpit caddy
$P up -d --no-build --pull never --wait --wait-timeout 180
$P ps
```

`setup_production.py` 以独占方式创建 `.env.production`（已存在则失败），生成全新的四组随机凭据且不回显，域名只接受 DNS 主机名（不接受 URL、IP、端口、通配符）。它不复制本地 `.env`，因此本地教学库的数据与凭据不会进入生产。未填真实服务时仍是 mock 模型与内部 Mailpit，只能当流程演示。

首次启动是空库：注册账号，教师用邀请码兑换后建课。如果部署的是合成验收实例，需在应用首次启动、`bootstrap_tools` 创建平台服务账号之前，按 [acceptance.md](acceptance.md) 的夹具说明导入；离线 seed 命令要额外传 `-e DJANGO_HTTPS_ONLY=0`，仅该进程关闭跳转。已有真实账号的库不能导入夹具。

升级已有部署前必须先备份，并在隔离环境验证迁移与恢复。不要执行 `down -v`，不要复用本地 `campusclaw-team` 的卷。运行中的容器不会自动换镜像，重建后记录提交号和镜像 ID。

### 内部 CA 预演

```bash
python scripts/rehearse_https.py --output-dir ../.https-new-run --project https-rehearsal-new-run
```

脚本构建本次项目的镜像，然后在独立内部网络、新数据库和新附件卷上用合成数据启动全部服务（mock 模型、内部 Mailpit、无宿主端口）。输出目录必须在仓库外且为新目录，项目名必须以 `https-rehearsal-` 开头。客户端显式信任导出的本地 CA 根证书并校验主机名，不跳过 TLS 验证。检查项：健康检查与 SPA、三类身份登录、成绩与跨班权限、安全 Cookie、后台 CSRF 正反例、伪造协议头与 IP 头、HTTP 跳转、mock SSE。结束后所有资源和失败日志保留，不执行清库；再次验证请换新项目名。限流用例会留下 429 记录，同一来源 IP 在随后一分钟内登录可能受影响。结果见 [reports/https-deployment.md](../reports/https-deployment.md)。

## 备份与恢复演练

`scripts/rehearse_recovery.py` 做一次完整备份，并在隔离环境中恢复、逐项比对。只用 Python 标准库，通过参数数组调用 Docker，不需要宿主机装 PostgreSQL 客户端，也不读取 `.env`。

```bash
# 本地默认 Compose 项目（脚本忽略宿主的 COMPOSE_* 环境变量）
python scripts/rehearse_recovery.py --backup-dir ../.backups/recovery-new-run

# 生产项目：必须显式给出项目与文件合并顺序
python scripts/rehearse_recovery.py --backup-dir ../.backups/production-new-run \
  --project campusclaw-production --env-file .env.production \
  --compose-file docker-compose.yml --compose-file deploy/compose.production.yml
```

使用自定义环境或 Compose 文件时必须提供 `--project`。备份前脚本核对 `db` 与 `backend` 是同一项目中运行的常规服务（不是 one-off 容器），且后端配置指向该 `db` 的默认端口 5432 和相同库名、角色、口令；不符就在导出前失败，避免把另一个库当成源。

| 步骤 | 做法 |
| --- | --- |
| 数据库快照 | 源库开启 `REPEATABLE READ READ ONLY` 事务，在同一事务内对所有 public 表按行排序计算 SHA-256 摘要，`pg_dump --snapshot` 使用同一快照；不暂停应用 |
| 媒体 | 归档前后核对每个文件的大小与字节哈希，遇到变动或符号链接失败；文件字段引用必须在归档中找到 |
| 恢复 | 用源 PostgreSQL 的镜像 ID 创建新数据库，专用内部网络、无宿主端口、无 Web/worker/模型/SMTP；`pg_restore --exit-on-error` |
| 比对 | 逐表内容摘要、文件字节、引用关系一致；序列只检查"下一个取号不会撞上已有最大值" |
| 收尾 | 成功和失败都保留备份与 `evidence.json`；不调用 `rm`、`down`、`prune`，不改源课程、成绩、答卷和附件 |

备份目录必须在仓库外且是新目录，已存在则拒绝。备份含密码哈希、令牌和附件，只放在有访问控制的私有目录，不进 Git；POSIX 下目录权限为 0700，Windows 继承父目录权限。失败返回非零，查看该次私有诊断日志；重跑换新目录。异常中断可能留下运行中的隔离容器，按证据里的准确资源名处理，不要模糊匹配批量删除。

演练实测见 [reports/recovery-rehearsal.md](../reports/recovery-rehearsal.md)（本机三次成功，用时是本机缓存条件下的观察值），脚本测试 `scripts/tests/test_recovery.py`。

## 如何验证

```bash
docker compose ps                              # 各服务 healthy / running
curl -fsS http://localhost:5174/health/        # 就绪检查（数据库故障时 503）
python -m unittest discover -s scripts/tests -p 'test_*.py'   # 生产配置生成、恢复脚本边界、冒烟脚本、安全用例文件（make check 也会执行）
```

## 生产 HTTPS 的验收条件（备选方案，未执行）

若改用 Caddy 方案部署到有域名的服务器，由另一位组员在同一提交上验证并记录公网 URL、提交号、镜像 ID、时间、执行者和脱敏证据：受信任的 HTTPS 与 HTTP 跳转；学生、教师三条主路径；流式对话；真实 SMTP 与模型；越权与失败恢复；备份恢复；冻结后的容量与 RPO/RTO。

## 已知限制

- 隧道地址不固定：Quick Tunnel 没有账号也没有可用性保证，`cloudflared` 重启后地址会变，需要同步更新 [report.md](../report.md) 抬头和 [reports/public-deployment.md](../reports/public-deployment.md)。固定地址需要在 Cloudflare 上有域名并改用命名隧道。
- 服务在本机运行，机器关机、断网或 `cloudflared` 退出时公网不可访问。
- 注册验证码发到本机 Mailpit，公网访客收不到，只能用提供的演示账号；模型是 mock。
- 隧道访客共用同一个限流来源，见 [security.md](security.md#公网隧道cloudflare)。
- Caddy 生产 HTTPS 方案没有部署到公网（没有域名和服务器），决定记录见 [decisions.md](decisions.md)。
- RPO、RTO、数据保留周期、容量目标没有冻结。恢复演练的计时包含本机建容器、恢复与校验，不是真实故障下的 RTO。
- 恢复工具备份数据库与媒体，不备份 Caddy 私钥和生产环境变量，这两项需按受控流程另行保管；不支持云数据库、非默认端口或跨网络的数据库。
- 数据库与文件系统之间不是原子快照，备份应选在没有资料修改的时段。
- 备份没有加密，没有异地副本，没有定期备份计划，没有做跨机器下载恢复。
- 预演使用本地 CA，不覆盖 DNS 与 ACME 公网签发、服务器防火墙、真实模型与邮件。
- `sandbox-runner` 挂载 `docker.sock`，须部署在专用主机。
- 后端镜像为单阶段、以 root 运行；`backend` 启动时执行迁移，不支持多副本。
