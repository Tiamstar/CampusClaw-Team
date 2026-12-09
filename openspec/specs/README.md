# 长期规约目录与归档规则

写给要查规约或要归档变更的成员：`openspec/specs/` 放已归档的长期规约，这里列出每个 capability 的来源，并说明以后一个 change 怎样归档。

2026-12-08 由仓库所有者决定，执行 `openspec archive` 把 8 个 change 一并归档：生成 19 个 capability、共 89 条 Requirement，`openspec validate --all --strict --no-interactive` 通过 19 项。归档时规约格式合法，但有 3 项任务未勾选（4.8、4.9、5.3）；其中 4.8 与 5.3 已在 2026-12-09 按仓库所有者陈述勾选，现为 215/215 项已勾选（见下表），也不等于每个 change 都完成了独立验收：各 change 的独立验收目前只有组员陈述（2026-12-08），没有原始记录，见 [reports/acceptance-independent-rerun.md](../../reports/acceptance-independent-rerun.md)。

本学期未实现的能力（E2 课堂互动、E6 完整预览与笔记、E7 中除成绩通知以外的部分）已按“没有实现就不保留”的原则移出 OpenSpec，不再有对应的 change；`tasks.md` 的勾选只反映仓库里已有测试或运行记录的事实。

## 目录约定

| 位置 | 内容 |
| --- | --- |
| `openspec/specs/<capability>/spec.md` | 已归档的长期规约（本目录），Requirement 的现行原文 |
| `openspec/changes/<change>/` | 进行中的变更：`proposal.md`、`design.md`、`tasks.md`、`specs/<capability>/spec.md`、`.openspec.yaml`；目前没有进行中的变更 |
| `openspec/changes/archive/<日期>-<change>/` | 归档后的变更原件（proposal、design、tasks、当时的 spec），由 `openspec archive` 生成 |

change 目录用动词加名词的无日期名；归档时由工具加日期前缀。已归档的 Requirement 要改动时新建 change，用 MODIFIED 条目提出，归档时合并，不直接改本目录下的文件。

## capability 索引

“来源 change”是 `openspec/changes/archive/` 下的目录名；任务勾选、proposal 与 design 在那里。

| capability | 内容 | 来源 change | Requirement 数 |
| --- | --- | --- | --- |
| [`ai-platform`](ai-platform/spec.md) | 五项 AI 能力的服务端行为：模型网关、带来源检索、可取消智能体、教学技能、MCP 确认与用量监控 | `2026-12-08-establish-course-foundation` | 7 |
| [`course-core`](course-core/spec.md) | 课程三条主路径、班级隔离与异步任务的受理和恢复 | `2026-12-08-establish-course-foundation` | 5 |
| [`delivery-security`](delivery-security/spec.md) | 隔离与审计、文件安全、反例回归，以及 HTTPS、性能与恢复演练、CI 门禁、容器交付 | `2026-12-08-establish-course-foundation` | 9 |
| [`quiz`](quiz/spec.md) | 测验：五类题、组卷、限时作答、幂等交卷、确定性评分与教师复核 | `2026-12-08-add-core-teaching-loop` | 8 |
| [`forum`](forum/spec.md) | 课程论坛：匿名边界、相似帖、AI 答疑草稿与教师发布、未答复提醒 | `2026-12-08-add-core-teaching-loop` | 4 |
| [`gradebook`](gradebook/spec.md) | 成绩册、学情统计、诊断报告与只读数据工具 | `2026-12-08-add-core-teaching-loop` | 5 |
| [`knowledge`](knowledge/spec.md) | 知识图谱抽取与校对、资源关联、掌握度与复习路径 | `2026-12-08-add-core-teaching-loop` | 4 |
| [`baseline-delivery`](baseline-delivery/spec.md) | 第一版基座的来源、检查命令、冒烟与演示模式检索 | `2026-12-08-import-personal-baseline` | 4 |
| [`teaching-catalog`](teaching-catalog/spec.md) | 内置教学技能目录、应用方向绑定与脚本工具 | `2026-12-08-teaching-skill-catalog` | 3 |
| [`homework`](homework/spec.md) | 作业提交、人工批改与成绩公开、文件预览、截止校验与删除 | `2026-12-08-homework-review` | 5 |
| [`security-hardening`](security-hardening/spec.md) | 认证限流、成员邮箱隐私、只读接口无写入、MCP 响应上限 | `2026-12-08-security-math` | 3 |
| [`math-display`](math-display/spec.md) | LaTeX 公式的安全渲染 | `2026-12-08-security-math` | 1 |
| [`exam-bank`](exam-bank/spec.md) | 试卷识别入库、图文题组、组卷、题库技能与逐题评阅建议 | `2026-12-08-exam-bank-agent` | 6 |
| [`course-shell`](course-shell/spec.md) | 课程导航、地址恢复、操作反馈、加载占位与首页 | `2026-12-08-ux-foundation` | 6 |
| [`assessment-authoring`](assessment-authoring/spec.md) | 成绩权重、组卷草稿、裁图与题库筛选的界面校验与恢复 | `2026-12-08-ux-foundation` | 4 |
| [`forum-experience`](forum-experience/spec.md) | 论坛解决方案标记、回复搜索、相似讨论提示、草稿恢复与稳定地址 | `2026-12-08-ux-foundation` | 5 |
| [`grade-notifications`](grade-notifications/spec.md) | 成绩公开后的站内通知与已读状态 | `2026-12-08-ux-foundation` | 1 |
| [`grading-workspace`](grading-workspace/spec.md) | 待批改入口、按题对比批改、批量 AI 评阅与未保存保护 | `2026-12-08-ux-foundation` | 5 |
| [`learning-views`](learning-views/spec.md) | 学生复习进度、学情概览与错题清单 | `2026-12-08-ux-foundation` | 4 |
| 合计 | 19 个 capability | 8 个 change | 89 |

各 change 的 Requirement 数：`add-core-teaching-loop` 21、`establish-course-foundation` 21、`exam-bank-agent` 6、`homework-review` 5、`import-personal-baseline` 4、`security-math` 4、`teaching-skill-catalog` 3、`ux-foundation` 25。Requirement ID 到代码、测试与证据的对应见 [docs/requirements-traceability.md](../../docs/requirements-traceability.md)。

## 归档时未勾选的任务

归档时有 3 项未勾选，现状如下。8 个 `tasks.md` 合计 215 项任务，已全部勾选。

| 任务 | change | 现状 |
| --- | --- | --- |
| 4.8 | `establish-course-foundation` | 已勾选（2026-12-09）：仓库所有者确认 main 分支保护已启用；必需状态检查与审批人数等规则项未核对，规则页截图未入库，以 GitHub Settings → Branches 为准 |
| 4.9 | `establish-course-foundation` | 已勾选（2026-12-09）：红色记录是转移前 35 次因账单锁定失败的运行（#35 等），绿色记录是 #36 至 #39；红色不是缺陷触发的，CI 上没有“缺陷被门禁拦住”的运行，这一点的证据仍是本机先红后绿 |
| 5.3 | `import-personal-baseline` | 已勾选（2026-12-09）：同 4.8（与 DLV-003 为同一件事） |

CI 远端成功运行已有 4 次（均为 Success）：#36（PR #10 opened，8 分 13 秒）、#37（手动触发于 `407612e`）、#38（PR #10 synchronize，7 分 11 秒）、#39（push 到 `main`，提交 `2972898`，7 分 16 秒），读自 GitHub Actions 页面，日期 2026-12-09，见 [reports/pipeline.md](../../reports/pipeline.md)。分支保护已启用但规则项未入库，没有“CI 失败时合入被拦住”的演示记录，因此“CI 阻止不合格代码合入”仍没有可复查的证据。公网访问通过 Cloudflare 隧道完成，地址会变且依赖本机运行，固定域名不在本学期范围。

## 以后归档一个 change 的条件

1. `tasks.md` 中本 change 范围内的任务全部为 `[x]`，且每条 `evidence:` 能打开；不适用的任务写明原因后删除，不能留空勾选。本次 2026-12-08 归档是例外：4.8、4.9、5.3 未勾选即归档（均已于 2026-12-09 补勾），原因见上表。
2. 非主实现者按 [docs/acceptance.md](../../docs/acceptance.md) 在独立环境验收，并用 [docs/templates/acceptance-record.md](../../docs/templates/acceptance-record.md) 登记。目前登记的只有组员陈述，原始输出待补；补齐前这一条只算“有口头结论”。
3. 每个 `spec.md` 以 `## Purpose` 开头且不少于 50 字。缺失时归档会生成占位的 Purpose，随后 `validate --strict` 会失败。
4. 变更涉及的 PR 已由另一名成员评审并合入 main。
5. `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate <change> --strict --no-interactive` 退出 0。

## 归档步骤

```sh
npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive <change> --yes
npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive
```

归档后做三件事：确认 `openspec/specs/<capability>/spec.md` 已生成；更新 [docs/requirements-traceability.md](../../docs/requirements-traceability.md) 与其他文档中的路径；在 PR 描述里贴出两条命令的退出码。同一 capability 目录被两个 change 同时新增时归档会冲突，新 change 要改已有 capability 时用 MODIFIED，不要重名新增。
