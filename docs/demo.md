# 演示

写给要复跑演示或录制录屏的组员：怎样在干净环境里走完老师规定的四步演示、复跑高风险三查和先红后绿，以及 3 分钟录屏怎么拍。判据来自课程的 [第 10 课交付清单](https://devops.hello1023.com/课程任务清单-第10课.html) 与 [第 11 课评分细则](https://devops.hello1023.com/课件/第11课-课件-展示与复盘/index.html)。验收流程与记录方式见 [acceptance.md](acceptance.md)。

## 1 准备干净环境

在新目录里用独立的 Compose 项目和合成账号，凭据只留在本机。夹具提供课程 A、B 和账号 T_A（课程 A 教师）、S_A1（仅属 A）、S_B1（仅属 B），导入步骤与顺序约束见 [acceptance.md 第 3 节](acceptance.md#3-夹具)：先 `make prepare`、`migrate`、`seed_acceptance`，再 `make up`。导入命令会打印两门课的 ID，记为 `COURSE_A`、`COURSE_B`。

```sh
git clone https://github.com/zhaosimuyunyu/CampusClaw-Team.git campusclaw-rehearsal   # 不要 --depth，红绿对照要取旧提交
cd campusclaw-rehearsal
git rev-parse HEAD && git status --short                                          # 记录完整提交号，工作区应干净
export COMPOSE_PROJECT_NAME=campusclaw-rehearsal
# 按 docs/acceptance.md 第 3 节导入夹具并 make up
curl --noproxy '*' --fail http://127.0.0.1:5174/health/                         # 200
```

端口被占用时按 `.env.example` 改本次演练的端口。不用夹具时，按 [README.md](../README.md) 的"创建教师和学生账号"手工建两门课。

## 2 四步演示

| 步骤 | 课程判据 | 接口与预期 |
| --- | --- | --- |
| 登录 | 登录拿到令牌 | `POST /api/auth/login/` 返回 200，body 含 `access`、`refresh` |
| 提交 | 提交作业直接返回 202 和任务标识 | `POST /api/assignments/{id}/submit/` 返回 202，body 含 `task_id`；同一 `Idempotency-Key` 重放返回原任务，内容变了返回 409 |
| 轮询 | 观察 pending → running → succeeded | `GET /api/submission-tasks/{task_id}/`，`status` 取 `pending`、`running`、`succeeded`、`failed`，另有 `accepted_at`、`started_at`、`finished_at`。他人查询返回 404 |
| 跨班讲义 | 换班级 B 账号访问班级 A 讲义，返回 404 | `GET /api/files/{id}/download/`：课程 A 成员 200，课程 B 的学生 404 |

处理完成只表示提交和附件可用，作业此时没有正式分数，教师复核发布后学生才看到成绩。

命令序列（在装有 `curl` 和 `python3` 的主机上执行；夹具密码通过环境变量读取，不写进命令行）：

```sh
B=http://127.0.0.1:5174/api
export ACCEPTANCE_FIXTURE_PASSWORD   # 需已在当前 shell 里设置为导入时的密码
login() {   # 参数：邮箱；输出 access 令牌
  python3 -c 'import json,os,sys;print(json.dumps({"email":sys.argv[1],"password":os.environ["ACCEPTANCE_FIXTURE_PASSWORD"]}))' "$1" \
  | curl -sS --noproxy '*' -X POST "$B/auth/login/" -H 'Content-Type: application/json' -d @- \
  | python3 -c 'import json,sys;print(json.load(sys.stdin)["access"])'
}
field() { python3 -c 'import json,sys;d=json.load(sys.stdin)
for k in sys.argv[1].split("."): d=d[k]
print(d)' "$1"; }
TA=$(login t_a@acceptance.example.invalid)     # 教师
SA=$(login s_a1@acceptance.example.invalid)    # 课程 A 学生
SB=$(login s_b1@acceptance.example.invalid)    # 课程 B 学生

# 教师准备讲义和作业
HANDOUT=$(mktemp -d)/handout-a.txt; echo '合成讲义 A' > "$HANDOUT"
FILE_ID=$(curl -sS --noproxy '*' -X POST "$B/courses/$COURSE_A/materials/" -H "Authorization: Bearer $TA" \
  -F title=讲义A -F "file=@$HANDOUT" | field attachment.id)
DUE=$(date -u -d '+2 days' +%Y-%m-%dT%H:%M:%SZ)
ASSIGN_ID=$(curl -sS --noproxy '*' -X POST "$B/courses/$COURSE_A/assignments/" -H "Authorization: Bearer $TA" \
  -H 'Content-Type: application/json' -d "{\"title\":\"演示作业\",\"due_at\":\"$DUE\"}" | field id)

# 步骤 2：提交，期望 202 与 task_id
RESP=$(curl -sS --noproxy '*' -w '\n%{http_code}' -X POST "$B/assignments/$ASSIGN_ID/submit/" \
  -H "Authorization: Bearer $SA" -H 'Idempotency-Key: demo-1' -F 'text_content=合成作答')
echo "$RESP"                                  # 最后一行是状态码，应为 202
TASK_ID=$(echo "$RESP" | head -n1 | field task_id)

# 步骤 3：轮询，直到 succeeded（任务很快完成时可能采不到 running）
for i in 1 2 3 4 5 6; do
  curl -sS --noproxy '*' "$B/submission-tasks/$TASK_ID/" -H "Authorization: Bearer $SA"; echo
  sleep 1
done

# 步骤 4：同班 200，跨班 404；响应头里有 X-Request-ID，供审计回查
for t in "$SA" "$SB"; do
  curl -sS --noproxy '*' -D - -o /dev/null "$B/files/$FILE_ID/download/" -H "Authorization: Bearer $t" | grep -iE '^HTTP|^x-request-id'
done
```

审计回查：把上面的 `X-Request-ID` 或提交回执里的任务号，与后端容器里的审计记录对照。

```sh
docker compose exec -T backend python manage.py audit_events --minutes 30 --limit 50
```

输出为单行 JSON，字段有操作人、时间、动作、对象、状态、请求号、技能标识、耗时。同一次提交的受理事件与后台完成事件共享请求号。

### 从公网地址执行

本机 `make up` 之后执行 `make tunnel`（见 [deployment.md](deployment.md#公网访问cloudflare-隧道)），把上面命令序列里的 `B` 换成隧道地址即可：

```sh
B=https://<make tunnel 打印的地址>/api
```

公网访客不能注册（验证码发到本机 Mailpit），`login` 用提供的演示账号（教师、A 班学生、B 班学生，凭据单独提供，不在仓库里），`COURSE_A`、`COURSE_B` 换成演示课程的 ID。命令里的 `--noproxy '*'` 是为访问本机地址加的，本机必须经代理才能上网时，访问公网地址去掉它。`audit_events` 回查要在运行服务的那台机器上执行。预期与本机相同：登录 200、提交 202、轮询到 `succeeded`、外班下载 404；另可确认 `https://<地址>/admin/` 返回 404。2026-12-08 的实测输出见 [reports/public-deployment.md](../reports/public-deployment.md)。

可用脚本复跑这四步（登录、混合检索带来源、提交 202 后轮询到 succeeded、外班访问与不存在资源同为 404）：`python3 scripts/verify_public.py --base https://<地址> --creds <账号文件>`，或 `make verify-public BASE=https://<地址> CREDS=<账号文件>`。账号文件放在仓库外，格式见脚本文件头注释；任一步不符合预期时退出码非 0。

2026-12-06 在主干 `17cc8a5` 上的 HTTP 预演结果见 [reports/demo-rehearsal-20261206.md](../reports/demo-rehearsal-20261206.md)：登录 200、提交 202、轮询采到 pending 与 succeeded（两次响应）、跨班 404；running 没有被 HTTP 轮询采到，由 `backend/core/test_homework.py` 的 `test_submission_task_lifecycle_is_private_and_does_not_grade` 在处理期间断言。该预演由实现者在本机完成，本文的命令序列在编写时没有重新执行，复跑时以实际输出为准。

## 3 复跑高风险三查与门禁

三查各 2 项用例，逐项记录退出码：

| 主题 | 记录与命令 |
| --- | --- |
| 并发 | [reports/risk-concurrency.md](../reports/risk-concurrency.md) |
| 事务 | [reports/risk-transaction.md](../reports/risk-transaction.md) |
| 权限 | [reports/risk-authz.md](../reports/risk-authz.md) |

统一门禁，需先 `make prepare`，前置软件见 [README.md](../README.md#检查命令)：

```sh
make check
make check-security
```

### 先红后绿

同一组回归用例在旧实现上失败、在当前实现上通过。缺陷是 `6883d5d` 的 `scan_forum_reminders.py` 把五项扫描放在同一个 `try` 里，论坛扫描抛异常就跳过自动交卷；修复提交 `4dcd605`。完整字段（改坏位置、红屏与绿屏退出码、修复提交）以 [reports/gate-red-green.md](../reports/gate-red-green.md) 为准，命令如下：

```sh
red_dir=$(mktemp -d)
git show 6883d5d:backend/core/management/commands/scan_forum_reminders.py > "$red_dir/scan_forum_reminders.py"
docker compose run --rm --no-deps -v "$red_dir/scan_forum_reminders.py:/app/core/management/commands/scan_forum_reminders.py:ro" backend python manage.py test core.test_scheduled_tasks --noinput
echo red_exit=$?
docker compose run --rm --no-deps backend python manage.py test core.test_scheduled_tasks --noinput
echo green_exit=$?
rm -rf "$red_dir"
```

预期：`red_exit=1`，2 项中 1 项失败（`expire_attempts` 期望调用 1 次，实际 0 次）；`green_exit=0`，2 项通过。前置：`.env` 已生成、`backend` 镜像已构建；用例不连数据库，不需要先启动 `db`。

## 4 队友复跑表

由另一名成员在新目录执行并填写，附脱敏证据和录屏时间点。已完成的那一次复跑没有原始记录，说明见 [reports/acceptance-independent-rerun.md](../reports/acceptance-independent-rerun.md)；下表留给带原始输出的复跑，可用 `python3 scripts/record_rerun.py --who "<姓名>"` 生成。

| 检查 | 执行人 / 日期 / 完整提交号 | 实际结果与证据 | 判定 |
| --- | --- | --- | --- |
| 新目录启动与健康检查 | 未执行 | 未执行 | 未执行 |
| 四步演示及审计字段 | 未执行 | 未执行 | 未执行 |
| 并发、事务、权限三查 | 未执行 | 未执行 | 未执行 |
| `make check`、`make check-security` 及先红后绿 | 未执行 | 未执行 | 未执行 |

使用者反馈见 [reports/feedback.md](../reports/feedback.md)：教师、A 班学生、B 班学生各一次会话，使用者由 AI 代理扮演；记录格式见 [templates/user-feedback.md](templates/user-feedback.md)。

## 5 录屏脚本（不超过 3 分钟）

课程要求：开头介绍，依次运行报告中的验证命令并展示结果，再登录系统走核心功能。课堂答辩 5 分钟，不现场跑环境，由这段录屏承担演示。

| 时间 | 画面 | 旁白要点 |
| --- | --- | --- |
| 0:00–0:20 | 仓库首页和终端 `git rev-parse HEAD` | CampusClaw 面向高校教师和学生：教师发布作业、复核 AI 批改建议后才公开成绩，学生可查提交处理进度。报出仓库地址、提交号、两名成员的分工（见 [team.md](team.md)） |
| 0:20–1:20 | 终端依次运行：`make check`、`make check-security`、先红后绿的两条 `docker compose run`、三查的命令 | 每条命令先出现命令行，结果画面停留约 2 秒，退出码用 `echo` 打出。`make check` 和三查耗时长，录制时快进（右下角字幕"快进 ×N"），保留命令与最后的汇总和退出码；红屏退出 1、绿屏退出 0 必须同屏可见 |
| 1:20–2:40 | 浏览器或手机：学生登录 → 提交作业（202 与任务号）→ 状态 pending 到 succeeded → 换课程 B 学生下载课程 A 讲义得 404 → 教师登录复核并发布 → 终端 `audit_events` 回查请求号 | 登录凭据和令牌用遮挡盖住，只保留状态码、任务号和请求号；轮询若直接到 succeeded，旁白如实说明 running 由回归用例断言 |
| 2:40–3:00 | `report.md` 与 `reports/` 目录 | 一句话收尾：证据与命令都在 `report.md` 和 `reports/`，未完成项（AI 代理扮演的使用者反馈、独立复跑无原始记录、临时隧道地址）直接说出 |

录制注意：

1. 先在独立环境准备好课程 A、B 和账号，课程 A 有讲义与作业，录制时不再等待启动。浏览器部分可以用公网隧道地址，录制前先 `curl` 确认地址仍有效（重启后会变）。
2. 字幕写出每条命令的目的和退出码，快进段标注倍速。
3. 登录凭据、验证码、令牌、邮箱遮挡；不拍真实学生信息。
4. 录完在 `report.md` 开头填视频下载地址，并把各段的时间点写进第 4 节的复跑表。

## 6 课堂答辩顺序

按 [report.md](../report.md) 六节顺序，每人讲自己负责的部分；两人的分工事实见 [team.md](team.md)，具体谁讲哪一节待两人商定。

| 时间 | 内容 |
| --- | --- |
| 0:00–0:30 | 第 1 节：一句话介绍 |
| 0:30–1:30 | 第 2 节：AI 产出与七类核查清单（[AGENTS.md](../AGENTS.md)） |
| 1:30–2:30 | 第 3 节：三份审核记录，各指出手段、对象、判据、结果 |
| 2:30–3:30 | 第 4 节：并发、事务、权限三查 |
| 3:30–4:30 | 第 5 节：门禁与录屏 |
| 4:30–5:00 | 第 6 节：复盘，选项 C 被误读的返工（[前后对照](../reports/review-batch-quiz-review.md)） |

## 现状

| 项 | 状态 | 说明 |
| --- | --- | --- |
| 公网访问 | 已完成，Cloudflare 隧道 | 四步演示已从公网地址走通，见 [reports/public-deployment.md](../reports/public-deployment.md) |
| 录屏 | 已完成 | 已上传（文件「演示录屏-3分钟.mp4」，有效期至 2027-01-08 01:40），下载地址在 `report.md` 抬头 |
| 队友独立复跑 | 已完成，无原始记录 | 见 [reports/acceptance-independent-rerun.md](../reports/acceptance-independent-rerun.md) |
| 使用者反馈 | 3 名使用者，由 AI 代理扮演 | 见 [reports/feedback.md](../reports/feedback.md) |
| 手机端实际演示 | 未做；只有桌面端与浏览器视口模拟 | 用手机访问公网地址即可补上 |

## 已知限制

- 提交处理很快，HTTP 轮询可能采不到 `running`，这一状态由后端回归用例覆盖。
- 登录成功的审计行在 `ab21097` 之前操作人为空，复跑旧提交会看到该缺口，见 [reports/review-03.md](../reports/review-03.md)。
- 先红后绿的原始终端输出没有保存，只有各次复跑的退出码摘要。
