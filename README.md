# CampusClaw Team

CampusClaw 面向高校课程教师和学生，提供资料检索、课程答疑、作业与测验、成绩册和学情分析。AI 提供草稿与建议，正式成绩由确定性规则和教师复核流程控制。

[课程项目报告](report.md) · [使用导览](docs/ux-user-guide.md) · [演示复跑](docs/demo-rehearsal.md) · [贡献指南](CONTRIBUTING.md)

## 当前功能与验收入口

| 功能 | 当前实现及证据 |
| --- | --- |
| 课程基础与作业 | 登录、课程角色、异步资料索引及课程助手。学生首次提交作业返回 202 与任务 ID，可查询处理状态；教师可以发起 AI 批改草稿，复核并发布正式成绩，学生查看公开的逐项错题与讲解。[资料索引](docs/material-index-delivery.md) · [作业工作流](docs/coursework-ai-delivery.md) |
| E1 测验与题库 | 五类题、试卷识别草稿、固定与随机组卷、自动保存、服务端截止、确定性客观评分和教师复核。[测验](docs/quiz-delivery.md) · [试卷识别](docs/exam-bank-delivery.md) |
| E3 论坛 | 帖子回复、匿名、相似讨论、教师确认后发布带引用的 AI 草稿、未答复提醒。[论坛](docs/forum-delivery.md) |
| E4 成绩册与学情 | 权重、快照、Excel、个人和班级学情，以及经教师复核发布的 HTML/PDF 诊断。[成绩册](docs/gradebook-delivery.md) · [学情与 MCP](docs/learning-mcp-delivery.md) · [诊断报告](docs/diagnostic-delivery.md) |
| E5 图谱与复习 | 知识点抽取、教师校对与无环审批、掌握度着色、先修复习路径和站内间隔提醒。[知识图谱](docs/graph-delivery.md) · [复习路径](docs/review-path-delivery.md) |

E2 课堂互动、E6 完整预览与笔记、E7 统一通知与日程仍有待交付范围。基础文件预览、成绩通知及复习待办已有实现。组员独立验收、正式手机录屏和真实用户反馈按实际结果登记。公网按本轮约定为附加项，团队容量、RPO、RTO 和保留周期待确定。[选题对照](reports/course-requirements-20261128.md) · [本轮范围](docs/delivery-scope.md)

## 技术栈

| 部分 | 当前实现 |
| --- | --- |
| 前端 | Vue 3、TypeScript、Vite、Vitest，版本见 frontend/package-lock.json |
| 后端 | Python 3.13、Django 5.2、DRF、SimpleJWT、ASGI / Gunicorn / Uvicorn |
| 数据 | PostgreSQL 16、pgvector 2048 维嵌入、pg_trgm 关键字检索、Docker 数据卷 |
| AI | OpenAI 兼容或 Anthropic 接口、默认 mock、SSE、技能目录、MCP Streamable HTTP |
| 执行与部署 | Docker Compose、Nginx、Mailpit、内部执行代理、临时隔离容器 |

Python 的四个组件都使用各自 requirements.lock。当前异步对话依附 SSE 请求；资料索引已使用数据库持久化任务及独立 index-worker，支持 202 受理、取消、重试和重启恢复，见 [索引交付](docs/material-index-delivery.md)。AI 作业批改/错题讲解使用独立 coursework-worker，逐项建议需教师复核公开，见 [作业 AI 闭环](docs/coursework-ai-delivery.md)。

## 教学技能与应用

当前内置目录为 16 项教学技能，覆盖备课设计、作业测评、个别辅导、错题复习、编程实验和资料研读。13 项按固定版本改编自公开 MIT 教学技能，保留原文和许可。调研与清单见 [教学技能选型](docs/teaching-skills-research.md)。

进入课程的“能力中心”，任课教师在“AI 应用”选择教学方向后自动绑定对应内置技能，保留知识库默认偏好，全班共用；学生只读使用。个人上传保持私有，不能绑定到公共助手。详情见 [课程助手权限与版本](docs/course-assistant-delivery.md)。技能广场支持按教学方向和实际来源筛选。详情可查看中文步骤、参考文件与固定版本来源。

## 从空目录启动

准备 Git、Python 3.13、Docker Desktop Linux 引擎。首次构建需要网络下载镜像和依赖。自动检查额外需要 Node.js 22 或 24。

```sh
git clone https://github.com/Tiamstar/CampusClaw-Team.git
cd CampusClaw-Team
git switch main
python scripts/setup_local.py
docker compose --profile build build sandbox-image
docker compose build
docker compose pull db mailpit
docker compose up -d --no-build --pull never --wait --wait-timeout 180
```

`setup_local.py` 一次性生成四个随机凭据到 `.env`，已有配置会保留。Compose 默认项目为 `campusclaw-team`。隔离演练可先设置新的 `COMPOSE_PROJECT_NAME`，并使用独立本机端口。后端和 worker 在同一项目内共用镜像。

隔离镜像下载慢时可指定镜像源重试，其余启动步骤相同。

```sh
docker compose --profile build build --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple --build-arg APT_MIRROR=mirrors.tuna.tsinghua.edu.cn sandbox-image
```

- 应用入口为 http://localhost:5174 。
- 测试邮箱为 http://localhost:8026 。
- 就绪检查为 http://localhost:5174/health/ ，数据库连接失败返回 503。
- 存活检查为 http://localhost:5174/health/live/ 。
- 管理后台为 http://localhost:5174/admin/ 。

创建管理员后，在后台 Teacher invites 创建教师邀请码。应用注册的邮箱验证码可在 Mailpit 查看，用户兑换教师邀请码后创建课程，学生用课程码加入。

```sh
docker compose exec backend python manage.py createsuperuser
docker compose ps
```

默认 mock 可用于本地对话与流程验证。真实模型、RAG 需在 `.env` 填写 `MODEL_PROVIDER`、模型地址、名称和密钥，以及 `EMBEDDING_BASE_URL`、模型、密钥和 2048 维配置，再重建后端。OpenAI/Anthropic 协议及根地址、`/v1` 地址兼容说明见 [模型配置](docs/model-configuration.md)。真实 SMTP 按 `.env.example` 配置。

真实服务验证记录见 [教学更新](reports/teaching-update.md)。新克隆使用自己的服务配置，示例中的密钥字段保持为空。

## 检查与开发

启动数据库并构建后端后，运行统一检查。它检查运维脚本安全边界、迁移漂移、后端回归、前端测试和生产构建，任一失败都会返回非零退出码。

```sh
python scripts/check.py
npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive
```

HTTP 冒烟会创建并保留合成账号、课程和提交，请在独立的 mock 实例运行。在新演练目录配置 `COMPOSE_PROJECT_NAME=campusclaw-rehearsal`、`APP_PORT=35174` 和 `MODEL_PROVIDER=mock`，按 `.env.example` 为其他宿主端口选择未占用的值，再按上面的步骤启动。

```sh
python scripts/smoke.py --project campusclaw-rehearsal --base http://127.0.0.1:35174 --sandbox --retain-fixtures --output reports/smoke-rehearsal.local.json
```

如果调整了配置，请同时更新 `--project` 和 `--base`，确保两者指向同一个已启动的实例。每次运行请选择尚不存在的证据文件路径。

安全检查需要 Python 环境安装 `pip-audit==2.10.1`，并将 Gitleaks 8.30.1 加入 PATH。检查覆盖 Git 历史、待提交文件、四组 Python 锁文件及前端依赖。前端高危及以上阻断，当前全量审计及依赖覆盖维护依据见 [更新记录](reports/dependency-refresh.md)。

```sh
python -m pip install pip-audit==2.10.1
python scripts/check.py --security
```

Linux/macOS 也可运行 `make check` 和 `make check-security`。GitHub Actions 配置了分支 push 和 PR 的检查与构建。远端运行结论见 [流水线记录](reports/pipeline.md)。

前端热更新可在 `frontend` 下执行 `npm ci`、`npm run dev`，开发代理指向后端本机 8001 端口。后端代码变更后执行 `docker compose build backend`，再用 `docker compose up -d --no-build --pull never` 更新后端和共用其镜像的 worker。

## 审计与运维

API 响应包含服务端生成的 `X-Request-ID`。元数据审计记录成功、拒绝与工具调用，运维人员可按用户、技能和时间查询。

```sh
docker compose exec -T backend python manage.py audit_events --minutes 60 --limit 100
docker compose logs --tail 100 backend
docker compose down
```

审计中 `tokens=null` 表示未知用量。HTTP 元数据审计和完整响应耗时采用各自口径，监控另有模型、任务、处理和排队时间。成功登录记录账号 ID，异步作业的受理与终态共享原请求 ID。[耗时监控](docs/latency-monitor-delivery.md) · [作业审计复验](reports/review-demo-audit-20261206.md)

`down` 保留数据库和文件卷。独立HTTPS配置、生产端口隔离和可执行内部CA预演见 [生产部署说明](docs/production-deployment.md)；实际18项本地结果见 [审核](reports/https-deployment.md)。生产发布前仍需完成域名/服务器、公网受信证书、备份恢复、容量与独立验收；本机预演不代表公网交付。

完整本地备份与隔离恢复可运行 `python scripts/rehearse_recovery.py --backup-dir ../.backups/recovery-new-run`。目标必须是仓库外的新目录；备份含私人数据，不能上传仓库。脚本不覆盖源库，在独立内部网络恢复并比较所有表、附件及引用，保留备份和停止的恢复容器。前提、实际结果与RPO/RTO限制见 [恢复演练](docs/recovery-rehearsal.md)。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| `backend/core/` | Django 业务入口、服务、迁移和后端回归 |
| `frontend/src/` 与 `frontend/tests/` | Vue 工作区、路由、API 客户端和交互回归 |
| `scripts/` 与 `apitest/` | 统一门禁、冒烟、压测、恢复工具及接口验收反例 |
| `deploy/`、`mcp_server/`、`sandbox_runner/`、`sandbox_image/` | 部署覆盖、MCP 服务和受控执行 |
| `openspec/`、`docs/`、`reports/` | 规约、现行操作说明和按执行时间保留的证据 |

## 规约、验收与历史

- 当前演练从 [团队验收包](docs/team-acceptance-packet.md) 开始。复用 [隔离合成夹具](docs/acceptance-fixtures.md)、[课程演示清单](docs/demo-rehearsal.md) 和 [录屏脚本](docs/demo-recording-script.md)。
- [需求追踪矩阵](docs/requirements-traceability.md) 对应 OpenSpec 和验收编号。[验收计划](docs/acceptance-plan.md) 给出场景，当前完成度以报告和实际执行记录为准。
- [工程规则](AGENTS.md) 约定规约、自测与成员交叉审核。[项目章程](docs/project-charter.md)、[初期架构草案](docs/architecture-and-contracts.md) 和 [v0.1.0 基座记录](docs/baseline-v0.1.0.md) 保留最初的设计与验收边界。
