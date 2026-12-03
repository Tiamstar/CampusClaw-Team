# 课程演示复跑清单

基线为主干合并提交 `a375de7`。每次执行另记完整 SHA、机器和浏览器、执行人、日期及证据位置。以下判据来自 [第 10 课交付清单](https://devops.hello1023.com/课程任务清单-第10课.html) 和 [第 11 课评分细则](https://devops.hello1023.com/课件/第11课-课件-展示与复盘/index.html)。

## 1 从干净环境启动

在队友机器上的新目录执行，使用独立 Docker 数据和合成身份。Compose 的 worker 使用固定本地镜像名，请在一个没有既有 CampusClaw 数据和容器的 Docker 引擎中运行，使用 Compose 文件的默认项目名以匹配 worker 镜像。若默认端口已占用，按 `.env.example` 调整当前演练的端口。凭据、加入码、验证码以及浏览器请求中的 Authorization 留在私有环境。

```sh
git clone https://github.com/Tiamstar/CampusClaw-Team.git campusclaw-rehearsal
cd campusclaw-rehearsal
git rev-parse HEAD
git status --short
python3 scripts/setup_local.py
docker compose build
docker compose --profile build build sandbox-image
docker compose up -d --no-build --pull never --wait --wait-timeout 180
docker compose ps
curl --noproxy '*' --fail http://127.0.0.1:5174/health/
```

按 [启动说明](../README.md) 使用 Mailpit 注册合成账号，以教师 A、学生 A、教师 B 创建两个隔离课程。沿用 [团队验收包](team-acceptance-packet.md) 记录环境与角色。可先用同机浏览器移动设备视口预演。实际手机验证另记设备和访问方式。

## 2 第 10 课四步

| 步骤 | 课程判据 | 当前项目该看什么 |
| --- | --- | --- |
| 登录 | 手机浏览器登录拿到令牌 | 使用学生 A 正常登录，记录 POST `/api/auth/login/` 的 200 和请求 ID。录屏遮挡凭据和令牌。 |
| 提交 | 提交作业直接返回 202 和任务标识 | 学生提交 `/api/assignments/{id}/submit/` 当前首次保存返回 **201**。教师向 `POST /api/submission-versions/{id}/ai-tasks/` 发起 AI 批改任务才返回 **202**，记录任务 ID。两笔请求均要展示。 |
| 轮询 | 页面查询观察 pending → running → succeeded | 当前批改任务的成功路径是 **queued → running → draft**，由教师复核后发布成绩。轮询 `GET /api/coursework-tasks/{id}/`，将实际观测到的状态与任务事件分别记录。mock 只用于不调用真实模型的回归，结构化草稿须在授权的真实模型环境或显式测试替身中分别验证。[批改任务说明](coursework-ai-delivery.md) |
| 跨班讲义 | 换班级 B 账号，访问班级 A 讲义返回 404 | 直接下载讲义 `GET /api/files/{id}/download/` 本分支对非成员返回 **404**。资料索引任务详情 `GET /api/index-tasks/{id}/` 对外班账号返回 **404**，这是另一项检查。把两条实际返回分别记入记录。 |

按课程原判据登记步骤 2–3 的契约差异。资料索引可作为另一条异步演示，上传 202 后走 queued → running → succeeded，真实完成需要配置可用嵌入服务。快速任务可查看返回的阶段历史，未采到的轮询状态按实记录。最后按请求 ID 回查审计，记录课件要求的字段及任何缺项。[资料索引](material-index-delivery.md)

## 3 复跑高风险三查与门禁

按各记录的命令复跑，逐项写下退出码和实际断言。并发核对同一答卷只生成一份评分版本和索引唯一领取。事务核对失败后业务记录与文件回滚。权限分别核对同班学生、外班身份及撤权后工具结果。

- [并发](../reports/risk-concurrency.md) · [事务](../reports/risk-transaction.md) · [权限](../reports/risk-authz.md)
- [随机组卷评审](../reports/review-random-bank-quiz.md) · [定时任务红绿评审](../reports/review-scheduled-task-isolation.md) · [MCP 确认评审](../reports/review-mcp-confirmation.md)

```sh
python3 scripts/check.py
python3 scripts/check.py --security
```

统一门禁需 Node.js 22 或 24 和 npm，安全门禁另需 README 指定版本的 Gitleaks 与 pip-audit。录屏需看到实际执行的命令及结果。要现场重现自动交卷先红后绿，可只在演练容器中挂载旧版命令文件，使用当前版的同一用例。旧版期望失败且 `expire_attempts` 调用次数为 0，当前版两项通过。执行两次并分别记录退出码。

```sh
red_dir=$(mktemp -d)
git show 6883d5d:backend/core/management/commands/scan_forum_reminders.py > "$red_dir/scan_forum_reminders.py"
docker compose run --rm --no-deps -v "$red_dir/scan_forum_reminders.py:/app/core/management/commands/scan_forum_reminders.py:ro" backend python manage.py test core.test_scheduled_tasks --noinput
printf 'Red exit code: %s\n' "$?"
docker compose run --rm --no-deps backend python manage.py test core.test_scheduled_tasks --noinput
printf 'Green exit code: %s\n' "$?"
```

## 4 队友独立记录

每轮复制下表，保存实际结果和脱敏证据链接。录屏附对应时间点。老师要求的真实用户反馈另按 [反馈模板](templates/user-feedback.md) 记录每人的问题、去向和复验。

| 检查 | 执行人／时间／完整 SHA | 实际结果及证据 | 判定或待修项 |
| --- | --- | --- | --- |
| 新目录启动与健康 | 待填写 | 待填写 | 待执行 |
| 四步及审计字段 | 待填写 | 待填写 | 待执行 |
| 并发、事务、权限 | 待填写 | 待填写 | 待执行 |
| 全量门禁及红绿录屏 | 待填写 | 待填写 | 待执行 |


## 本机预演记录

2026-12-03，Codex 在 `a375de7196665e718df9310f69428d623ff70fba` 上复跑。宿主脚本 20 项通过。定时任务使用当前测试用例，容器挂载旧命令文件时 2 项中 1 项失败，退出 1；使用当前命令时 2 项通过，退出 0。并发、事务和权限用例在独立 PostgreSQL 项目上共 6 项通过，退出 0。演练数据库容器已停止，卷保留。

本机全量门禁因缺少可执行的 npm 在前置检查停止。提交和轮询的契约差异来自当前代码与课件对照，本轮未录制完整手机路径。队友独立复跑及签署待执行。

讲义授权修复的隔离 PostgreSQL 回归通过。班内下载仍为 200，跨班讲义返回 404，其他作业附件的访问控制也通过同一用例。
