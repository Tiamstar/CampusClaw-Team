# CampusClaw Team

高校课程教师用它管理讲义、作业、测验和成绩，学生在本班范围内检索讲义、向课程助手提问、提交作业并查看批改与错题；AI 只给草稿和建议，正式成绩由教师复核后发布。

[课程项目报告](report.md) · [文档索引](docs/README.md) · [工程规则](AGENTS.md) · [贡献指南](CONTRIBUTING.md)

## 一条命令启动

前置：Git、Python 3.13、Docker（Linux 引擎，Compose v2）。首次构建需联网下载镜像和依赖。

```sh
git clone https://github.com/zhaosimuyunyu/CampusClaw-Team.git
cd CampusClaw-Team
make up
```

`make up` 依次执行：生成 `.env`（四个随机凭据，已有则保留）、构建 sandbox 镜像、构建其余镜像、拉取 db 与 mailpit、`docker compose up -d --wait`。命令展开见 `make -n up`；`make down` 停止服务并保留数据卷。

- 下载慢时指定镜像源（对所有镜像的 apt 与 pip 步骤生效）：`make up MIRROR_ARGS="--build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple --build-arg APT_MIRROR=mirrors.tuna.tsinghua.edu.cn"`。
- 隔离演练先设置新的 `COMPOSE_PROJECT_NAME` 并改本机端口，避免与已有环境冲突。

| 入口 | 地址 |
| --- | --- |
| 应用 | http://localhost:5174 |
| 公网（隧道，需 `make tunnel`） | 地址见 `make tunnel` 的输出和 [reports/public-deployment.md](reports/public-deployment.md) |
| 管理后台 | http://localhost:5174/admin/ |
| 测试邮箱 Mailpit | http://localhost:8026 |
| 就绪检查（数据库不可用返回 503） | http://localhost:5174/health/ |
| 存活检查 | http://localhost:5174/health/live/ |

默认使用 mock 模型，可走通登录、讲义索引与检索、作业提交与异步受理、测验与成绩等流程；mock 模式下讲义用本地哈希向量建索引，只用于演示，不代表语义检索质量。接入真实模型和嵌入服务（`EMBEDDING_BASE_URL`、`EMBEDDING_API_KEY`、`EMBEDDING_MODEL`，维度 2048）见 [docs/configuration.md](docs/configuration.md)；配置了真实模型却缺嵌入服务时索引会失败，不会静默降级。

## 创建教师和学生账号

1. 创建管理员：`docker compose exec backend python manage.py createsuperuser`。
2. 登录管理后台，在 Teacher invites 创建教师邀请码。
3. 在应用中注册教师账号；邮箱验证码在 Mailpit 查看。登录后兑换邀请码，创建课程，记下课程码。
4. 再注册一个学生账号（同样从 Mailpit 取验证码），用课程码加入课程。

要一次得到两门课、11 个合成账号和成绩数据，用夹具命令 `seed_acceptance`。它只能在空库、首次完整启动之前执行，步骤见 [docs/acceptance.md](docs/acceptance.md)。逐角色的操作见 [docs/user-guide.md](docs/user-guide.md)。

## 检查命令

| 命令 | 内容 | 前置 |
| --- | --- | --- |
| `make prepare` | 生成 `.env`、启动 db 容器、构建 backend 镜像 | Docker |
| `make check` | 迁移漂移、后端回归、前端测试与生产构建，任一失败返回非零 | `make prepare`；Node.js 22 或 24 |
| `make check-security` | 密钥扫描（Git 历史与工作区）、四组 Python 锁文件审计、前端依赖审计（高危阻断） | Gitleaks 8.30.1 在 PATH；`pip install pip-audit==2.10.1` |
| `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive` | 规约校验 | Node.js 20.19 以上 |

`make check` 与 `make check-security` 也是 CI 的两个步骤（`.github/workflows/baseline.yml`）。门禁规则与红线见 [AGENTS.md](AGENTS.md)，先红后绿记录见 [reports/gate-red-green.md](reports/gate-red-green.md)。

## 功能范围

内置 18 项教学技能（13 项改编自 MIT 许可的公开技能，5 项自建），9 个 AI 应用方向；清单见 [docs/features/assistant-and-skills.md](docs/features/assistant-and-skills.md)。

| 能力 | 一句话 | 文档 |
| --- | --- | --- |
| 课程与成员 | 登录、教师邀请码、课程码加入、按课程隔离 | [架构](docs/architecture.md) · [安全](docs/security.md) |
| 课程助手与技能 | SSE 流式问答、技能启停与绑定、课程公共助手 | [assistant-and-skills](docs/features/assistant-and-skills.md) |
| 讲义 | 上传后异步索引（202、取消、重试、重启恢复），检索命中带来源 | [materials](docs/features/materials.md) |
| MCP 工具 | 外部工具接入，写操作需一次性确认 | [mcp](docs/features/mcp.md) |
| 观测与审计 | 请求与技能耗时曲线、持续告警、审计日志 | [observability](docs/features/observability.md) |
| 作业 | 提交返回 202 与任务号，AI 批改草稿，教师复核后公开，错题与讲解 | [coursework](docs/features/coursework.md) |
| 测验与题库 | 五类题、试卷识别草稿、固定与随机组卷、服务端截止与确定性评分 | [quiz-and-question-bank](docs/features/quiz-and-question-bank.md) |
| 论坛 | 帖子、匿名、相似讨论、教师确认后发布带引用的 AI 草稿 | [forum](docs/features/forum.md) |
| 成绩册与学情 | 权重、快照、Excel 导出、个人与班级学情、HTML/PDF 诊断 | [grades-and-learning](docs/features/grades-and-learning.md) |
| 知识图谱与复习 | 知识点抽取与审批、掌握度、先修复习路径、间隔提醒 | [knowledge-graph-and-review](docs/features/knowledge-graph-and-review.md) |

## 技术栈

| 部分 | 实现 |
| --- | --- |
| 前端 | Vue 3、TypeScript、Vite、Vitest，版本见 `frontend/package-lock.json` |
| 后端 | Python 3.13、Django 5.2、DRF、SimpleJWT、Gunicorn + Uvicorn（ASGI） |
| 数据 | PostgreSQL 16、pgvector（2048 维）、pg_trgm 关键字检索 |
| AI | OpenAI 兼容或 Anthropic 协议，默认 mock；SSE；MCP Streamable HTTP |
| 部署 | Docker Compose、Nginx、Mailpit、受控执行代理与隔离容器 |

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `backend/core/` | Django 视图、服务、模型、迁移、管理命令、后端回归 |
| `frontend/src/`、`frontend/tests/` | Vue 工作区、路由、API 客户端、前端回归 |
| `mcp_server/`、`sandbox_runner/`、`sandbox_image/` | MCP 服务、受控执行代理、隔离执行镜像 |
| `deploy/` | 生产 HTTPS 覆盖配置与本机演练配置 |
| `scripts/`、`apitest/` | 门禁、冒烟、压测、恢复工具；接口反例 |
| `openspec/` | 规约与变更：`specs/` 是已归档的长期规约（19 个 capability），`changes/` 放进行中的变更，`changes/archive/` 放 2026-12-08 归档的 8 个 change |
| `docs/`、`reports/` | 现行文档；评审、三查、压测等证据 |

## 文档地图

| 想了解 | 去哪里 |
| --- | --- |
| 所有文档 | [docs/README.md](docs/README.md) |
| 课程报告与分工 | [report.md](report.md) |
| 需求与变更 | [openspec/](openspec/)、[需求追踪](docs/requirements-traceability.md) |
| 证据索引 | [reports/README.md](reports/README.md) |
| 提交与评审流程 | [CONTRIBUTING.md](CONTRIBUTING.md)、[AGENTS.md](AGENTS.md) |

## 状态与已知缺口

| 项目 | 状态 | 依据 |
| --- | --- | --- |
| 公网访问 | 已完成：Cloudflare 隧道，从公网走通四步演示。地址在隧道重启后会变；服务在本机运行，关机即不可用 | [reports/public-deployment.md](reports/public-deployment.md) |
| 远端 CI | 工作流已配置并在本机逐步跑通；仓库转移到新账号后连续 4 次远端运行全部成功（#36 至 #39，含 PR #10 和 push 到 `main`）。转移前 35 次运行因账号账单锁定失败 | [reports/pipeline.md](reports/pipeline.md) |
| main 分支保护 | 已由仓库所有者启用；具体规则项以 GitHub Settings → Branches 为准，规则页截图未入库 | [reports/pipeline.md](reports/pipeline.md) |
| 交叉验证 | 两位成员对每项重大功能做过交叉验证，另一名成员已独立复跑并确认无问题；当时没有原始记录 | [reports/acceptance-independent-rerun.md](reports/acceptance-independent-rerun.md) |
| 使用者反馈 | 3 名使用者（由 AI 代理扮演）的完整会话与 13 条发现的处理结果 | [reports/feedback.md](reports/feedback.md) |
| E2 课堂互动、E6 完整预览与笔记、E7 统一通知与日程 | 未实现，规约已移除；成绩通知与复习待办已实现 | [docs/decisions.md](docs/decisions.md) |
