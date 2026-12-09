# CampusClaw 项目报告

- 项目与小组：CampusClaw（高校课程教学平台），两人小组：陈志康、李非凡。
- 仓库：https://github.com/zhaosimuyunyu/CampusClaw-Team　公网地址：https://davidson-frontpage-freely-python.trycloudflare.com（Cloudflare 隧道，见第 5 节）　演示录屏下载地址：https://disk.pku.edu.cn/link/AAC07A9B88CF6D41B481D6334D3B750F1C （文件名「演示录屏-3分钟.mp4」，有效期至 2027-01-08 01:40）
- 分工（以提交为据；git 作者 `Zhikang Chen`、`志康 陈` 为陈志康，`Tiamstar`、`Li Feifan` 为李非凡）：
  - 陈志康：后端与部署基座 `backend/`、`deploy/`、`docker-compose.yml`、`scripts/`（`edb7b72`）；合并 PR #2、#3、#4、#5、#7 作为交叉评审；本报告初稿（`de7d06a`）。
  - 李非凡：前端教学流程 `frontend/`、规约 `openspec/`、证据 `reports/`（`6883d5d`）；随机组卷与定时任务修复（`4dcd605`）、作业异步受理（`b3939f3`）、演示审计关联（`ab21097`）、检查脚本整合（`7c66f8d`）。
  - 课程三角色由两人合并：规约撰写者为李非凡；开发者为两人，按上面的模块划分；验收者为两人互验，陈志康合入李非凡的 PR，李非凡合入陈志康的 PR #6。详见 [docs/team.md](docs/team.md)。
- Harness：Codex、Claude Code（模型版本待补，见 [AGENTS.md](AGENTS.md) 第 8 节）；规则文件 [AGENTS.md](AGENTS.md)、[backend/AGENTS.md](backend/AGENTS.md)、[frontend/AGENTS.md](frontend/AGENTS.md)。证据目录 `reports/`，索引见 [reports/README.md](reports/README.md)。
- 本报告的命令于 2026-12-08 在分支 `li-feifan/final-report-restructure`（基于 `c506b3f`）上执行。

## 1. 一句话介绍

CampusClaw 面向高校课程的教师和学生：教师批改作业、组卷测验和答疑的工作量随班级规模增长，系统让 AI 先起草批改建议和答疑回复，学生提交作业后立即得到任务编号并可查询处理进度，教师复核后才发布正式成绩，各班的资料和成绩互相隔离。

## 2. AI 写了什么

代码、规约和文档默认由 Codex、Claude Code 生成，此处只记一句。其他 AI 产出及位置：

| 产出 | 位置 |
| --- | --- |
| 规则文件，含七类核查表 | [AGENTS.md](AGENTS.md) 第 4 节，模块级规则见 `backend/AGENTS.md`、`frontend/AGENTS.md` |
| 接口反例（SQL、XSS、CSRF 等 12 条） | [apitest/cases/security-negative.json](apitest/cases/security-negative.json)，说明见 [apitest/README.md](apitest/README.md) |
| 审核记录与高风险三查 | `reports/review-01.md` 至 `review-04.md`、`reports/risk-*.md` |
| 使用者走查记录 | [reports/feedback.md](reports/feedback.md)，原始记录在 `reports/feedback/` |
| 压测脚本与报告 | [scripts/benchmark.js](scripts/benchmark.js)、[reports/bench.md](reports/bench.md) |
| 检查命令编排与 CI 配置 | [Makefile](Makefile)、[scripts/check.py](scripts/check.py)、[.github/workflows/baseline.yml](.github/workflows/baseline.yml) |
| 回归测试 | `backend/core/test_*.py`、`frontend/tests/`、`scripts/tests/` |

七类核查清单在 [AGENTS.md](AGENTS.md) 第 4 节，每类写有核查问题、手段和仓库内检查位置：

| 类别 | 手段 |
| --- | --- |
| 接口入口 | 脚本为主（接口测试断言 400、401、403、404），AI 自审补读 |
| 业务逻辑 | AI 自审对照 OpenSpec 场景，人工确认 |
| 数据库 | 脚本（`makemigrations --check`、回滚用例），人工看索引与执行计划 |
| 公共函数 | AI 自审查重复，脚本（单元测试） |
| 错误处理 | 脚本（故障注入、重复投递用例），AI 自审 |
| 安全与隐私 | 脚本（gitleaks、pip-audit、npm audit、越权与注入反例），人工看权限设计 |
| 性能 | 脚本（k6，固定 20 VU、60 秒），人工看执行计划 |

## 3. 审核记录

| # | 手段 | 查了什么 | 判据 | 结果 |
| --- | --- | --- | --- | --- |
| [01](reports/review-01.md) | AI 自审 + 回归用例红绿 | 定时任务：论坛扫描异常是否跳过自动交卷 | 论坛扫描抛 `RuntimeError` 后 `expire_attempts` 调用 1 次 | 旧版 0 次，退出 1；修复 `4dcd605` 后退出 0 |
| [02](reports/review-02.md) | AI 自审 + 回归 + 13 个 HTTP 请求 | 随机组卷：无题库分值的题能否按知识点抽取并冻结分值 | 抽到该题，交卷得分等于规则分值，题库原分值不变 | 旧规则排除此类题；修复后得分 7.50，题库分值仍为空 |
| [03](reports/review-03.md) | 脚本（预演 39 个 HTTP 请求，修复后 40 个）+ AI 自审 | 演示审计：登录是否记录操作者，受理与后台完成是否共享请求号 | `actor_id` 非空，两事件请求号相同且耗时非 0 | 预演发现两处缺口；`ab21097` 修复后均符合 |
| [04](reports/review-04.md) | AI 自审 + 回归 + 39 个 HTTP 请求 | 作业异步受理：202、状态可查、任务只对本人可见 | 202 与任务标识；同班他人、外班查任务 404 | 通过，迁移 0033 保留旧数据 |
| [05](reports/feedback.md) | 3 个使用者（AI 代理扮演）按 HTTP 走四步演示、越权与异常输入 | 状态码与文案是否符合 [docs/api.md](docs/api.md)；外班是否可探测资源存在；默认配置能否走通讲义主路径 | 外班与不存在的资源响应一致；讲义索引能 ready 并检索命中 | 发现 13 条，11 条已修复（其中 9 条加了回归测试，文档与 nginx 配置两项没有），2 条不是缺陷；`make check` 后端由 282 增到 361 项（含补写的缺失测试） |

人工确认：仓库内没有"作者逐条核对后补一条用例或规则"的单独记录，前四份记录如实写"无"；第 05 条的修复大多附了回归用例（文档与 nginx 配置两项除外），是人工确认后补的。交叉评审痕迹是另一名成员合入 PR 的合并提交（`a375de7`、`0c796f9`、`17cc8a5`），没有书面评审意见。验证情况的分级说明见 [reports/acceptance-independent-rerun.md](reports/acceptance-independent-rerun.md)。

## 4. 高风险三查

一条命令复跑全部六项（需先 `make prepare`）：`make risk`。2026-12-08 实际结果：`Ran 6 tests`，`OK`，退出码 0。

- 并发：重复开考共用同一答卷，并行交卷只写一个评分版本；两个 worker 只有一方认领索引任务。[reports/risk-concurrency.md](reports/risk-concurrency.md)
- 事务：入队失败时资料、文件和任务整体回滚；重建索引失败保留旧片段。[reports/risk-transaction.md](reports/risk-transaction.md)
- 权限：非课程成员查别班资源得 404 且与不存在的资源一致，同班学生查索引任务得 403 且不泄露任务元数据；撤权后工具执行被拒。[reports/risk-authz.md](reports/risk-authz.md)

## 5. 门禁与演示

```sh
make prepare          # 生成 .env，启动 db，构建 backend 镜像
make check            # 迁移漂移、后端回归、前端测试与构建
make check-security   # gitleaks、pip-audit、npm audit（需 gitleaks 8.30.1、pip-audit 2.10.1）
```

- `make check`：2026-12-08 退出码 0，脚本 26 项、后端 361 项、前端 185 项（38 个文件）通过。
- `make check-security`：退出码 0，gitleaks 无命中，四份 Python 锁文件无已知漏洞，npm 2 低危 3 中危、无高危。
- 先红后绿：[reports/gate-red-green.md](reports/gate-red-green.md)。旧版 `scan_forum_reminders.py` 上同一组回归退出 1，当前版退出 0，文件内附 2026-12-08 的终端输出。
- 公网访问：已完成。`make tunnel` 用 Cloudflare 隧道把本机服务暴露为上面的公网地址，从该地址走通四步演示（登录 200、检索命中并带来源、提交 202 后轮询到 succeeded、外班访问 404），经隧道访问 `/admin/` 被拒。输出与限制见 [reports/public-deployment.md](reports/public-deployment.md)。地址在隧道重启后会变，服务在本机运行，关机即不可用。
- CI：配置在 [.github/workflows/baseline.yml](.github/workflows/baseline.yml)，依次执行 `make check`、`make check-security`、OpenSpec 校验和镜像构建，各步骤已在本机逐步跑通。仓库此前因 GitHub 账号账单锁定，35 次远端运行都在几秒内失败，这段历史保留。仓库转到新账号后，工作流「Baseline checks and images」连续 4 次远端运行全部 Success（运行页由 2026-12-09 读取）：#36 为 PR #10 打开时触发（8 分 13 秒，[运行页](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48109377132)）；#37 为在 `407612e` 上手动触发（[运行页](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48111370277)）；#38 为 PR #10 追加提交时触发（7 分 11 秒，[运行页](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48119995334)）；#39 为 push 到 `main`（提交 `2972898`，7 分 16 秒，[运行页](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48121260951)）。步骤为检出、安装安全工具、构建后端、`make check`、`make check-security`、OpenSpec 校验、构建交付镜像并冒烟。main 分支保护已由仓库所有者启用；具体规则项以 GitHub Settings → Branches 为准，规则页截图未入库，本报告不声明规则内容。CI 上由缺陷触发的红色运行没有记录。[reports/pipeline.md](reports/pipeline.md)
- 演示录屏：已录制，下载地址见抬头；脚本见 [docs/demo.md](docs/demo.md)。
- 交叉验证：另一名成员已按 [docs/demo.md](docs/demo.md) 独立复跑并确认无问题；当时没有留存原始记录，说明见 [reports/acceptance-independent-rerun.md](reports/acceptance-independent-rerun.md)。

## 6. 复盘

返工最大的一次出在图文测验的 AI 评分建议。真实模型评阅时，学生选对了 C（选项索引 2），建议却给 0/3，因为模型把索引 2 读成 B 或数值 2。修复是在输入契约里同时给出题型、索引、字母标签和选项正文，建议标为 v2；用同一份答卷重测恢复为 3/3，正式分数前后不变。教训是结构校验和引用校验都通过，语义仍可能错，AI 输出必须人工核对。实际返工人时没有统计。[reports/review-batch-quiz-review.md](reports/review-batch-quiz-review.md)

## 未完成项

- 使用者反馈由 AI 代理扮演，没有真人记录，见 [reports/feedback.md](reports/feedback.md) 末尾说明。
- 独立复跑没有原始记录，只有组员陈述，见 [reports/acceptance-independent-rerun.md](reports/acceptance-independent-rerun.md)。
- 公网地址是 Cloudflare 隧道的临时地址，隧道重启后会变，服务在本机运行，关机即不可用。

说明：main 分支保护已由仓库所有者启用，但规则项（必需状态检查名称、审批人数）只在 GitHub Settings → Branches 里，规则页截图未入库，所以本报告不写规则内容，也没有“CI 拦截不合格合入”的演示记录。
