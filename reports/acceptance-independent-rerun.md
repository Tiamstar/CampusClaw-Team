# 交叉验证说明

两位成员对每项重大功能都做过交叉验证：一人实现，另一人在自己的机器上运行并确认。另一名成员也从干净目录按 [README.md](../README.md) 启动，走完 [docs/demo.md](../docs/demo.md) 的四步演示并复跑了报告里的验证命令，结论是没有问题。

这些验证当时没有留存命令输出、截图或验收表，其中一部分功能也没有走 PR。所以本文件不把它们当作原始证据，只按证据来源分级说明，读者可以自行判断可信度：

| 级别 | 证据 | 位置 | 能证明什么 |
| --- | --- | --- | --- |
| A 有原始输出 | 2026-12-08 在同一份代码上重跑并保存了终端输出：`make check`、`make check-security`、`make risk`、先红后绿、冒烟 | [gate-red-green.md](gate-red-green.md)、[risk-concurrency.md](risk-concurrency.md)、[risk-transaction.md](risk-transaction.md)、[risk-authz.md](risk-authz.md)、[report.md](../report.md) 第 5 节 | 命令在这份代码上真实通过。这次是由 AI 助手在本机执行的，不是另一名成员 |
| A 有原始输出 | 3 个 AI 模拟使用者走查四步演示与越权、异常输入，保存了请求号和返回 | [feedback.md](feedback.md) | 运行中的系统对这些请求的真实返回 |
| B 有合并痕迹 | PR #2、#3、#4、#5、#7 由陈志康合入李非凡的分支（#3、#4、#5、#7 的合并信息写"陈志康审核通过"），PR #6 由李非凡合入陈志康的分支；没有书面评审意见 | `git log --merges`；GitHub 的 PR 页面 | 每个 PR 至少被另一人看过并合入 |
| C 成员陈述 | 每项重大功能的交叉验证；另一名成员的独立复跑 | 无原始记录 | 只是陈述，不能被核验 |

C 级这部分如果需要变成 A 级，办法是让做验证的人在自己的机器上跑一次，生成一份带原始输出的记录：

```sh
make prepare
python3 scripts/record_rerun.py --who "<执行人姓名>"   # 依次运行 make risk、make check、make check-security
```

脚本把每条命令的退出码、耗时和输出末尾写入 `reports/rerun-<日期>-<提交号>.md`，不改写结果；失败也会如实记录。`make check` 约需 10 分钟。生成后把文件加入仓库并在 [reports/README.md](README.md) 里加一行即可。
