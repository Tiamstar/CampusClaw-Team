# reports/ 证据索引

给评审老师和新组员：[report.md](../report.md) 引用的每个证据文件在哪里、证明什么、怎么复跑、现在是什么状态。找不到的证据在表里标"缺失"，不用别的文件代替。

约定：命令在仓库根目录执行；带 `docker compose` 的命令需要 `.env`（`python3 scripts/setup_local.py` 生成）、`db` 容器和已构建的 `backend` 镜像；"状态"列只写仓库里能看到的事实。

## 1 课程评分文件

| 文件 | 证明什么 | 复跑命令 | 前置条件 | 状态 |
| --- | --- | --- | --- | --- |
| [review-01](review-01.md) | 定时任务故障隔离：AI 自审发现缺陷，脚本红绿，修复 `4dcd605` | 见文件"复跑"一节 | `.env`、`backend` 镜像（用例不连库） | 本机已复跑；无书面人工确认条目 |
| [review-02](review-02.md) | 题库随机组卷分值冻结：AI 自审 + 回归 + HTTP 复验，修复 `4dcd605` | 同上 | 另需 Node.js 22/24 跑前端用例 | 本机已复跑；无书面人工确认条目 |
| [review-03](review-03.md) | 演示审计缺口：脚本预演发现，修复 `ab21097`（PR #5） | 同上 | `.env`、`db`、`backend` | 本机已复跑；无书面人工确认条目 |
| [review-04](review-04.md) | 作业异步受理：AI 自审 + 脚本，实现 `b3939f3`（PR #4） | 同上 | `.env`、`db`、`backend`，冒烟另需全部服务就绪 | 本机已复跑；无书面人工确认条目 |
| [risk-concurrency](risk-concurrency.md) | 并发：重复开考与并行交卷只落一份，索引任务不被重复认领 | 文件内命令（2 项） | `.env`、`db`、`backend` | 本机通过；成员独立复跑待做 |
| [risk-transaction](risk-transaction.md) | 事务：上传入队失败整体回滚、重建失败保留旧索引 | 文件内命令（2 项） | 同上 | 同上 |
| [risk-authz](risk-authz.md) | 权限：同班学生 403、外班 404、撤权后工具被拒 | 文件内命令（2 项） | 同上 | 同上 |
| [gate-red-green](gate-red-green.md) | 门禁先红后绿：旧版 `scan_forum_reminders.py` 退出 1，修复 `4dcd605` 后退出 0 | 文件内命令 | `.env`、`backend` 镜像；`git` 能取到 `6883d5d` | 本机有记录；终端原始输出未保存，待复跑追加 |
| [pipeline](pipeline.md) | CI 配置与远端状态 | `gh run list --workflow baseline.yml`；`gh api repos/zhaosimuyunyu/CampusClaw-Team/branches/main/protection` | `gh` 已登录且有仓库权限 | 转移前 35 次运行因账单锁定失败；转移后 #36 至 #39 共 4 次运行全部成功（含 PR #10 与 push 到 `main`）；main 分支保护由所有者启用，规则项未入库（文内 2026-11-16 的 protected=false 查询已过期，未复查） |
| [bench](bench.md) | k6 压测：20 VU、60 秒，检索 P95 525.29 → 51.15 ms | 文件内"复现"一节 | 压测夹具 `prepare_benchmark`、k6 镜像 | 数据有效；当前 `scripts/benchmark.js` 已改为 202 流程，submit 数据未用新脚本重测 |
| [security-fix-log](security-fix-log.md) | 基础版安全缺陷的前后对照 | `docker compose run --rm backend python manage.py test core.test_baseline_security --noinput` | `.env`、`db`、`backend` | 回归在主干通过；原红屏对象 `5fb4aa7` 不在本仓库 |
| [security-baseline](security-baseline.md) | 密钥扫描、依赖审计结果 | `python3 scripts/check.py --security` | Gitleaks 8.30.1、pip-audit、Node.js 与 npm | 表为 2026-11-04 与 2026-11-16 两个时点；需在当前主干重跑 |
| [sec08-experiment](sec08-experiment.md) | 提示注入四步实验与审计日志 | 文件内 `verify_sec08` 命令 | 真实模型网关密钥、两个现有账号 | 已执行一次初测和一次复测；命令输出的 `reports/sec08-repeated.json` 是新路径，尚无该文件 |
| [security-negative](security-negative.md) | SQL/XSS/CSRF 反例 | 见 [apitest/README.md](../apitest/README.md) | 活的 backend、两个现有账号 | 18 项 HTTP 检查通过一次；浏览器 XSS 核对为人工记录 |
| [demo-rehearsal-20261206](demo-rehearsal-20261206.md) | 主干四步演示的 HTTP 预演和审计回查 | [docs/demo.md](../docs/demo.md) | 干净目录 + Docker | 本机已预演；队友独立复跑表全是"待填写" |
| [dependency-refresh](dependency-refresh.md) | npm 依赖 7 项中危清零 | `cd frontend && npm audit --registry=https://registry.npmjs.org` | Node.js、网络 | 2026-11-16 结果，需重跑 |
| [feedback.md](feedback.md) | 3 名使用者（AI 代理扮演）的完整会话、13 条发现及处理结果；原始记录在 `feedback/` | 见文件；修复的回归用例见表内 | 运行中的 `make up`，合成账号 | 已完成，11 条已修复 |
| [public-deployment.md](public-deployment.md) | Cloudflare 隧道公网访问；从公网地址走通四步演示的输出与限制 | `make tunnel`，再按文件内脚本访问公网地址 | `make up`、cloudflared、`.env` 的 `ALLOWED_HOSTS` 含 `.trycloudflare.com` | 已完成；地址在隧道重启后会变 |
| [runtime-drills.md](runtime-drills.md) | 停 worker 后提交仍 202 并恢复、nginx 错误返回 JSON、镜像不含密钥、exam-worker 健康检查 | `scripts/drill_worker_outage.py`、`scripts/verify_nginx_errors.py --outage`、`scripts/verify_images.sh`，见文件 | `make up` 已启动 | 已完成，全部 PASS |
| [negative-cases.md](negative-cases.md) | 并发保存、重复交卷、晚到任务、模型失败、权限攻击、数据缺失的负例清单，26 行逐项对应测试 | 文件内一条命令（28 个测试） | `make prepare` | 已完成 |
| [bench.md](bench.md) 的「202 受理流程」一节 | worker 运行与停止两组的提交压测：P95 223.1 ms 与 365.8 ms，错误 0% | 文件内 k6 命令；原始数据 `bench-submit-202-worker-on.json`、`bench-submit-202-worker-off.json` | k6 镜像、压测夹具 | 已完成 |
| [acceptance-independent-rerun.md](acceptance-independent-rerun.md) | 交叉验证与独立复跑的情况，按证据来源分级；当时无原始记录 | `python3 scripts/record_rerun.py --who "<姓名>"` 生成带原始输出的记录 | 干净目录 + Docker | 成员陈述，无原始记录 |

没有的东西：main 分支保护的规则页截图（保护已由所有者启用，规则项未入库；远端 CI 已连续 4 次运行成功，见 [pipeline.md](pipeline.md)）、真人使用者反馈（[feedback.md](feedback.md) 的使用者由 AI 代理扮演）。录屏已完成，下载链接在 [report.md](../report.md) 抬头。

## 2 审核记录 00-04

四列表格（手段 | 查了什么 | 判据 | 结果），每份注明手段来源、修复提交、新增用例、人工确认与交叉评审。"人工确认补用例或规则"一栏在仓库里都没有独立条目，各文件如实写"无"；交叉评审证据是另一名成员合入 PR 的合并提交。

| 编号 | 对象 | 手段来源 | 修复/实现提交 | 合并提交 |
| --- | --- | --- | --- | --- |
| [00-baseline](review-00-baseline.md) | 基础版七类审核（2026-11-04，历史基线） | AI 自审 + 脚本 | 导入提交 `edb7b72`、`6883d5d` | — |
| [01](review-01.md) | 定时任务故障隔离 | AI 自审 + 脚本红绿 | `4dcd605` | `a375de7` |
| [02](review-02.md) | 题库随机组卷与分值冻结 | AI 自审 + 脚本 + HTTP 复验 | `4dcd605` | `a375de7` |
| [03](review-03.md) | 演示审计缺口 | 脚本发现 + AI 自审 | `ab21097` | `0c796f9`（PR #5） |
| [04](review-04.md) | 作业异步受理 | AI 自审 + 脚本 | `b3939f3` | `17cc8a5`（PR #4） |

同期另两个 PR 也由另一名成员合入：#3（合并 `b964e9f`，演示清单与跨班讲义 404，无单独审核记录）和 #7（合并 `c506b3f`，文档与评分代码整理，对应 [review-repository-cleanup](review-repository-cleanup.md)）。

## 3 逐功能自审（非评分记录）

功能开发时每个改动各写一份自审，都是实现者自己写的，没有成员交叉签署，不作为课程审核记录计分。UX 编号的含义见 [docs/glossary.md](../docs/glossary.md)。

| 文件 | 内容 |
| --- | --- |
| [review-ux-foundation](review-ux-foundation.md) | 界面基础与组卷效率 |
| [review-ux-flow](review-ux-flow.md) | 选题恢复、论坛解决、保存反馈 |
| [review-ux-forum-discovery](review-ux-forum-discovery.md) | 论坛相似问题与搜索建议 |
| [review-ux-forum-drafts](review-ux-forum-drafts.md) | 论坛草稿恢复 |
| [review-ux-lazy-workspaces](review-ux-lazy-workspaces.md) | 工作区按需加载 |
| [review-ux-skeleton](review-ux-skeleton.md) | 工作区加载占位 |
| [review-ux-review-progress](review-ux-review-progress.md) | 复习进度 |
| [review-ux-learning-summary](review-ux-learning-summary.md) | 学情概览 |
| [review-ux-routing](review-ux-routing.md) | 课程稳定位置与浏览历史 |
| [review-ux-wrong-answers](review-ux-wrong-answers.md) | 错题复习入口 |
| [review-assignment-loading](review-assignment-loading.md) | 作业入口加载 |
| [review-bank-filters](review-bank-filters.md) | 题库组合筛选 |
| [review-course-overview](review-course-overview.md) | 课程首页 |
| [review-crop-preview](review-crop-preview.md) | 试卷裁图预览 |
| [review-forum-links](review-forum-links.md) | 论坛帖子稳定地址 |
| [review-grade-notifications](review-grade-notifications.md) | 成绩通知 |
| [review-grading-center](review-grading-center.md) | 跨课程批改中心 |
| [review-question-comparison](review-question-comparison.md) | 测验按题对比批改 |
| [review-request-error-panel](review-request-error-panel.md) | 按题工作台错误恢复 |
| [review-wrong-answer-state](review-wrong-answer-state.md) | 错题自评持久化 |

另有 10 份按功能线写的自审，同样是实现者自审：[batch-quiz-review](review-batch-quiz-review.md)（批量 AI 辅助评阅，复盘素材）、[repository-cleanup](review-repository-cleanup.md)、[mcp-confirmation](review-mcp-confirmation.md)、[sec08](review-sec08.md)、[performance](review-performance.md)、[latency-monitor](review-latency-monitor.md)、[exam-bank](review-exam-bank.md)、[editable-paper](review-editable-paper.md)、[model-configuration](review-model-configuration.md)、[quiz-experience](review-quiz-experience.md)。

## 4 证据 JSON、说明文档、生成命令

JSON 都是脱敏的合成数据。"无脚本"表示仓库里找不到生成它的命令，由执行者手工整理，不能直接复跑。

| JSON | 说明文档 | 生成命令 |
| --- | --- | --- |
| `acceptance-fixtures-evidence.json` | [acceptance-fixtures](acceptance-fixtures.md) | 夹具由 `manage.py seed_acceptance --allow-synthetic-fixtures` 创建；隔离演练的汇总无脚本 |
| `bench-summary.json`、`before20-*`、`after20-*`、`afterstats20-*`、`capacity{20,40,80}-*`（各 search/query/submit，共 18 个） | [bench](bench.md) | `scripts/benchmark.js`（k6）→ `python scripts/summarize_benchmark.py` |
| `bench-plan-before/after/after-analyze.json` | [bench](bench.md) | 手工 `EXPLAIN (ANALYZE, FORMAT JSON)`，无脚本 |
| `bench-integrity.json` | [bench](bench.md) | 压测后核对库状态，无脚本 |
| `ci-smoke-evidence.json` | [ci-smoke](ci-smoke.md) | `python scripts/smoke.py --sandbox --retain-fixtures --output <新文件>` |
| `smoke-result.json` | [boot-reproduce](boot-reproduce.md)（历史） | 旧版 `scripts/smoke.py` 的输出（20 个请求，历史） |
| `smoke-search.json` | 无 | 调试产物：k6 单 VU 跑 2 秒的检索试跑，不参与任何结论 |
| `confirmation-evidence.json` | [docs/features/mcp.md](../docs/features/mcp.md) | `manage.py verify_confirmations --real --teacher … --student …` |
| `confirmation-after.json` | 同上 | 浏览器点击确认后的整理，无脚本 |
| `demo-rehearsal-20261206-evidence.json` | [demo-rehearsal-20261206](demo-rehearsal-20261206.md)、[review-03](review-03.md) | 冒烟加数据库审计回读，无单独脚本 |
| `dependency-refresh-evidence.json` | [dependency-refresh](dependency-refresh.md) | 手工整理 `npm audit` 前后结果，无脚本 |
| `exam-bank-evidence.json` | [review-exam-bank](review-exam-bank.md) | 模型与浏览器记录，无脚本 |
| `model-flash-evidence.json` | [docs/features/quiz-and-question-bank.md](../docs/features/quiz-and-question-bank.md) | `manage.py verify_exam_recognition --output <文件>`（按字段与该命令的输出结构推断） |
| `forum-diagnostics-evidence.json` | [forum-diagnostics](forum-diagnostics.md) | 无脚本 |
| `https-deployment-evidence.json` | [https-deployment](https-deployment.md) | `python scripts/rehearse_https.py --output-dir <目录> --project <名称>`，结果在输出目录的 `evidence.json` |
| `latency-evidence.json` | [review-latency-monitor](review-latency-monitor.md) | `manage.py verify_latency --output <文件>` |
| `recovery-rehearsal-evidence.json`、`recovery-source-selection-evidence.json` | [recovery-rehearsal](recovery-rehearsal.md)、[recovery-source-selection](recovery-source-selection.md) | `python scripts/rehearse_recovery.py --backup-dir <目录>`，结果在 `<目录>/evidence.json` |
| `retained-chain-evidence.json` | [retained-chain](retained-chain.md) | `manage.py verify_retained_chain --teacher … --student … --course-id … --snapshot-id … --plan-id … --draft-id …` |
| `sec08-evidence.json`、`sec08-after.json` | [sec08-experiment](sec08-experiment.md) | `manage.py verify_sec08 --real --teacher … --student … --label <标签> --output <文件>` |
| `security-negative-evidence.json` | [security-negative](security-negative.md) | `manage.py verify_security_negative`，见 [apitest/README.md](../apitest/README.md) |
| `sustained-alert-evidence.json` | [sustained-alerts](sustained-alerts.md) | 无脚本：向真实课程插入人工终态失败任务后观察告警 |
| `teaching-evaluation.json` | [teaching-update](teaching-update.md) | `manage.py verify_teaching_skills --real --output <文件>` |
| `x01-evidence.json`、`x02-evidence.json` | [x01](x01.md)、[x02](x02.md) | `manage.py verify_x01 …`、`manage.py verify_x02 …`（均需 `--output` 新文件） |

`manage.py` 命令在 backend 容器内运行：`docker compose exec -T backend python manage.py <命令> …`。`*.local.json`、`*.local.txt` 被 `.gitignore` 忽略，是本机临时输出。

## 5 压测数据文件

`before20-*`、`after20-*`、`afterstats20-*` 是 60 秒对照，`capacity{20,40,80}-*` 是 20 秒容量探测，每组按 `search`、`query`、`submit` 三个目标各一个 k6 汇总 JSON。`bench-summary.json` 汇总全部 18 项，其中的 `script_sha256` 是 2026-11-16 所用脚本的哈希，不等于当前 `scripts/benchmark.js`（原因见 [bench.md](bench.md) 末节）。`bench-plan-*.json` 是三份执行计划，`bench-integrity.json` 是压测后的库状态核对。

## 6 历史快照

这些文件按写成时的状态保留，文件顶部已加"历史快照"说明，不要当作现状引用。

| 文件 | 过期之处 |
| --- | --- |
| [mvp-completion-audit-20261116](mvp-completion-audit-20261116.md) | 2026-11-16 的完成度审计，缺口和测试数量均已过期；引用的提交 `acca41d`、`48b42b5` 不在本仓库 |
| [course-requirements-20261128](course-requirements-20261128.md) | 2026-11-28 的课程要求核对，测试数量过期 |
| [boot-reproduce](boot-reproduce.md) | 2026-11-04 的启动复现，冒烟命令已更新，见 [ci-smoke](ci-smoke.md) |

其余文件中的测试数量（后端、前端、宿主脚本）都是各自写成时的快照，文件顶部有说明；现行数字以 [report.md](../report.md) 为准。以下提交号被记录引用但不在本仓库历史中，无法核验：`5fb4aa7`（个人项目基线）、`6c26036`（pipeline 记录的运行提交）、`7bf0054`（恢复演练脚本的原提交）。

[ui/](ui/)：375 px 视口与减少动态效果的真实 Chromium 测量（`ui/run-measure.sh`、`ui/measure-output.txt`、截图），对应 ux-foundation 1.2、1.6 与 security-math 4.2；页面由真实组件或 katex 渲染，不是完整应用。
