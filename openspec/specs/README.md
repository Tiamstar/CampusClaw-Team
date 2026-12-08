# 长期规约目录与归档规则

写给要归档变更的成员：`openspec/specs/` 放已验收的长期规约，这里说明一个 change 什么时候、怎么归档，以及当前每个 change 离归档还差什么。

目前本目录除本文件外没有 `<capability>/spec.md`：所有 change 仍在 `openspec/changes/` 下，尚未执行 `openspec archive`。各 change 的独立验收目前只有组员陈述（2026-12-08），没有原始记录，见 [reports/acceptance-independent-rerun.md](../../reports/acceptance-independent-rerun.md)；`openspec validate` 通过只说明格式合法。

本学期未实现的能力（E2 课堂互动、E6 完整预览与笔记、E7 中除成绩通知以外的部分）已按“没有实现就不保留”的原则移出 OpenSpec，不再有对应的 change；`tasks.md` 的勾选只反映仓库里已有测试或运行记录的事实。

## 目录约定

| 位置 | 内容 |
| --- | --- |
| `openspec/changes/<change>/` | 进行中的变更：`proposal.md`、`design.md`、`tasks.md`、`specs/<capability>/spec.md`、`.openspec.yaml` |
| `openspec/specs/<capability>/spec.md` | 归档后合并出的长期规约（本目录） |
| `openspec/changes/archive/<日期>-<change>/` | 归档后的变更原件，由 `openspec archive` 生成 |

change 目录用动词加名词的无日期名；归档时由工具加日期前缀。

## 归档条件

同时满足才归档：

1. `tasks.md` 中本 change 范围内的任务全部为 `[x]`，且每条 `evidence:` 能打开；不适用的任务写明原因后删除，不能留空勾选。
2. 非主实现者按 [docs/acceptance.md](../../docs/acceptance.md) 在独立环境验收，并用 [docs/templates/acceptance-record.md](../../docs/templates/acceptance-record.md) 登记。目前登记的只有组员陈述，原始输出待补；补齐前这一条只算“有口头结论”。
3. 每个 `spec.md` 以 `## Purpose` 开头且不少于 50 字。缺失时归档会生成占位的 Purpose，随后 `validate --strict` 会失败。
4. 变更涉及的 PR 已由另一名成员评审并合入 main。
5. `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate <change> --strict --no-interactive` 退出 0。

## 归档步骤

```sh
npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive <change> -y
npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive
```

归档后做三件事：确认 `openspec/specs/<capability>/spec.md` 已生成；更新 [docs/requirements-traceability.md](../../docs/requirements-traceability.md) 中的路径；在 PR 描述里贴出两条命令的退出码。同一 capability 目录被两个 change 同时新增时归档会冲突，目前 19 个 capability 目录名互不重复。

## 归档就绪表

状态以各 change 的 `tasks.md` 为准，最新进度用 `openspec list` 查看。表中任务编号对应各自 `tasks.md`。

| change | 实现状态 | 还差什么 | 能否归档 |
| --- | --- | --- | --- |
| `import-personal-baseline` | BASE-001 至 BASE-004 均已实现并有测试或运行记录；独立冷启动复现只有组员陈述 | 补 `setup_local.py` 不覆盖 `.env` 的测试（1.3）；CI 远端成功运行（5.2）与 main 分支保护（5.3）：仓库已于 2026-12-08 转到新账号，转移后尚无运行；分支保护需所有者设置（与 DLV-003 同一件事） | 否 |
| `teaching-skill-catalog` | EDU-001 至 EDU-003 已实现，18 项目录与应用绑定有测试；教学使用评审只有组员陈述 | 补 4 个测试（1.4、2.6、3.2、3.5） | 否 |
| `homework-review` | HW-001 至 HW-005 已实现：提交、批改、预览，以及截止校验与状态、作业与资料删除，均有测试；复核只有组员陈述 | 补测试（2.3）与迁移 `0008` 回填验证（1.5）；已知小缺口：并发提交与删除作业可能外键错误（见 design 的 Risks） | 否 |
| `security-math` | SM-001 至 SM-004 已实现：限流、隐私、MCP 上限、公式展示均有测试；复核只有组员陈述 | 补测试（3.2）与窄屏验证（4.2） | 否 |
| `exam-bank-agent` | EB-001 至 EB-006 已实现：上传识别、入库、组卷、整卷编辑均有测试；验收只有组员陈述 | 补上传校验与确认标志的测试（1.6、2.3）；`exam-worker` 健康检查运行记录（6.6） | 否 |
| `ux-foundation` | 六组能力的 25 条 Requirement 均已实现；验收只有组员陈述 | 9 条补测试或补验证任务（1.2、1.4、1.6、1.8、2.6、3.3、3.5、4.3、5.7） | 否 |
| `establish-course-foundation` | FND、AI、SEC（含 SEC-005 统一错误体）已实现并有测试；公网访问（Cloudflare 隧道）已完成，证据 reports/public-deployment.md | 并发认领与停机演练、P95 对照（1.6 至 1.8）；按 202 流程重测提交压测（4.4）；nginx 层 JSON 错误整机复验（3.7）；CI 远端成功、分支保护、红绿 CI 记录（4.7 至 4.9；转移后尚无运行，分支保护需所有者设置）；镜像无密钥与缺 `.env` 拒绝启动的运行记录（4.11） | 否 |
| `add-core-teaching-loop` | E1、E3、E4、E5 已实现并有测试 | 补开考窗口测试（1.3）；负例清单复跑（5.2）；公网复验（5.4）已完成，不再列入 | 否 |

不能在本学期内完成的项：CI 远端运行与分支保护（仓库已转到新账号，转移后尚无运行；分支保护需仓库所有者设置）。公网访问已通过 Cloudflare 隧道完成，地址会变且依赖本机运行，固定域名不在本学期范围。这些项会让 `establish-course-foundation` 无法完整归档；可选做法是把它们拆成单独的后续 change，再归档已完成部分，由全组在 [docs/decisions.md](../../docs/decisions.md) 中决定。
