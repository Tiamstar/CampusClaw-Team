# 基础版流水线

配置位于 `.github/workflows/baseline.yml`，在 main、codex 分支 push 或 PR 时执行，同一分支的新运行会取消旧运行。

2026-11-16本地修复：交付冒烟已适配助手revision和MCP一次性确认，独立mock项目29次真实HTTP检查及真实MCP/隔离执行通过，见 [执行记录](ci-smoke.md)。成功/失败保留合成业务数据并逐步写状态，CI失败仍尝试上传脱敏证据；临时runner结束后数据持久性受平台生命周期限制。当时无该提交的GitHub成功运行（2026-12-08 起的状态见文末更新）。

流水线依次初始化独立配置与数据库、构建后端、执行功能检查、安全检查和 OpenSpec 严格校验，再构建前端、MCP、执行代理及隔离镜像，启动服务并运行真实 HTTP/MCP/隔离执行冒烟。成功后保留对应提交号、镜像元数据和前后端镜像包七天。

基础版源码已提交到 `codex/baseline-v0.1.0`，首个提交为 `87c597ac67aa80dc7f9dc01fc1f1aec6980606a2`。

push 运行 `41791073786` 与 PR 运行 `41791217616` 均在开始执行步骤前被 GitHub 阻断。检查注释明确返回 `The job was not started because your account is locked due to a billing issue.`。这两次运行没有执行测试或构建，当时的远端结论是受账号账单限制阻塞。

（历史记录）仓库所有者处理账号账单锁定后，可重新运行工作流；仓库已于 2026-12-08 转到新账号，见本文末尾更新。当前本地功能与安全检查结果见 `gate-red-green.md`，本地镜像与真实工具验证见 `boot-reproduce.md`。

[首个 push 运行](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/41791073786) · [PR 运行](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/41791217616) · [基础版 PR](https://github.com/zhaosimuyunyu/CampusClaw-Team/pull/1)

[GitHub Actions 工作流记录](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/workflows/baseline.yml)

检查时 main 的 protected 为 false，当前账号具有 push 权限而无 admin 权限。仓库管理员需将检查配置为主干必需状态，团队成员完成交叉评审后再合入。

2026-11-16只读复查：最近旧运行41993300903（6c2603639e7b4447304e7b9c67a7a70b4536b1b6）仍在步骤开始前收到账号账单锁定注释；main protected=false，当前权限admin=false。未触发新运行，不能以旧运行代替当前提交CI。生产HTTPS本机预演另见 [审核](https-deployment.md)，不改变远端阻塞结论。

## 2026-12-08 更新：仓库转移后的状态

- 仓库已从 `Tiamstar/CampusClaw-Team` 转到 `zhaosimuyunyu/CampusClaw-Team`，旧地址自动跳转。转移前 Actions 页共 35 次运行（#1 至 #35），全部失败且每次只用 3 至 5 秒，是账号账单锁定的症状。
- 转移后推送分支并创建 PR #10（`li-feifan/final-report-restructure` 到 `main`，8 个提交）触发了运行 #36「Baseline checks and images」：结论 Success，用时 8 分 13 秒，[运行页](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48109377132)。步骤为检出、安装安全工具、构建后端、`make check`、`make check-security`、OpenSpec 校验、构建交付镜像并冒烟。这是转移后的第一次远端绿色运行；之后的运行见文末「2026-12-09 更新」。CI 上由缺陷触发的红色运行没有记录（转移前 35 次失败是账单锁定，不是缺陷）。
- 转移前，工作流的每一步已在本机实际跑过：`make check`（退出 0）、`make check-security`（退出 0）、OpenSpec 校验（9 个 change 通过，之后变为 8 个）、镜像构建、`scripts/smoke.py --sandbox`（40 个请求符合预期）。本次把 `timeout-minutes` 从 30 放宽到 60：后端测试约 8 分钟，加上沙箱镜像构建，托管机上可能超过 30 分钟。
- main 分支保护：写本节时尚未启用；2026-12-09 的状态见下节。

## 2026-12-09 更新：远端 CI 连续 4 次成功，main 分支保护已启用

以下 4 次运行的结论、触发方式和用时读自公开的 GitHub Actions 页面（读取日期 2026-12-09），工作流均为 `.github/workflows/baseline.yml` 的「Baseline checks and images」。转移前的 35 次失败（#1 至 #35）保留为历史。

| 运行 | 触发 | 对象 | 结论 | 用时 | 运行页 |
| --- | --- | --- | --- | --- | --- |
| #36 | pull_request opened | PR #10 | Success | 8 分 13 秒 | [48109377132](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48109377132) |
| #37 | workflow_dispatch | 提交 `407612e` | Success | 页面读取时未记录 | [48111370277](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48111370277) |
| #38 | pull_request synchronize | PR #10 | Success | 7 分 11 秒 | [48119995334](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48119995334) |
| #39 | push | `main`，提交 `2972898`「Update video link and harness details in report」 | Success | 7 分 16 秒 | [48121260951](https://github.com/zhaosimuyunyu/CampusClaw-Team/actions/runs/48121260951) |

- #39 是 `main` 上的 push 运行，说明工作流在主干上也能跑通。该提交于 2026-12-08 17:41 UTC 直接推到 `main`，不是经 PR 合入。
- main 分支保护：仓库所有者于 2026-12-09 告知“CI 和分支保护已经搞完”，即保护已由所有者启用。必需状态检查的名称、要求的审批人数等规则项，以 GitHub Settings → Branches 为准；仓库里没有规则页截图，`gh api repos/zhaosimuyunyu/CampusClaw-Team/branches/main/protection` 也未在本记录中执行。因此本仓库只能证明“所有者说已启用”，不能证明规则内容，也没有演示过“CI 失败时合入被拦住”。
- CI 上的红色记录：转移前 35 次失败运行（账单锁定，没有执行任何步骤），所有者解除锁定后才有 #36 至 #39 的绿色运行。没有由缺陷触发的 CI 红色运行；缺陷被门禁拦住的证据是本机 `make check` 的先红后绿，见 [gate-red-green.md](gate-red-green.md)。
