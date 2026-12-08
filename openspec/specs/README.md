# 长期规约目录与归档规则

写给要归档变更的成员：`openspec/specs/` 放已验收的长期规约，这里说明一个 change 什么时候、怎么归档，以及当前每个 change 离归档还差什么。

目前本目录除本文件外没有 `<capability>/spec.md`，因为没有任何 change 通过队友验收。仓库约定只有另一名成员验收通过才归档，作者不能代签；`openspec validate` 通过只说明格式合法。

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
2. 非主实现者按 [docs/acceptance.md](../../docs/acceptance.md) 在独立环境验收，并用 [docs/templates/acceptance-record.md](../../docs/templates/acceptance-record.md) 登记。
3. 每个 `spec.md` 以 `## Purpose` 开头且不少于 50 字。缺失时归档会生成占位的 Purpose，随后 `validate --strict` 会失败。
4. 变更涉及的 PR 已由另一名成员评审并合入 main。
5. `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate <change> --strict --no-interactive` 退出 0。

## 归档步骤

```sh
npx --yes --package=@fission-ai/openspec@1.15.0 openspec archive <change> -y
npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive
```

归档后做三件事：确认 `openspec/specs/<capability>/spec.md` 已生成；更新 [docs/requirements-traceability.md](../../docs/requirements-traceability.md) 中的路径；在 PR 描述里贴出两条命令的退出码。同一 capability 目录被两个 change 同时新增时归档会冲突，目前 22 个 capability 目录名互不重复。

## 归档就绪表

状态以各 change 的 `tasks.md` 为准，最新进度用 `openspec list` 查看。表中任务编号对应各自 `tasks.md`。

| change | 实现状态 | 还差什么 | 能否归档 |
| --- | --- | --- | --- |
| `import-personal-baseline` | 3 条 Requirement 均有测试或运行记录 | 补 `setup_local.py` 不覆盖 `.env` 的测试（1.3）；另一成员冷启动复现（1.6）；CI 远端成功运行与 main 分支保护（4.2、4.3，与 DLV-003 同一件事） | 否 |
| `teaching-skill-catalog` | 18 项目录与应用绑定已实现并有测试 | 补 4 个测试（1.4、2.6、3.2、3.5）；队友真实教学使用评审（4.1） | 否 |
| `homework-review` | 提交、批改、预览已实现并有测试 | 补测试（1.4、2.3、3.3）与迁移 `0008` 回填验证（1.5）；队友复核（4.1） | 否 |
| `security-math` | 限流、隐私、MCP 上限、公式展示已实现并有测试 | 补测试（2.3、3.2）与窄屏验证（4.2）；队友复核（5.1） | 否 |
| `exam-bank-agent` | 上传识别、入库、组卷、整卷编辑已实现并有测试 | 补上传校验与确认标志的测试（1.6、2.3）；`exam-worker` 健康检查记录（6.6）；队友验收（7.1） | 否 |
| `ux-foundation` | 六组能力已实现，25 条 Requirement 均有测试对应 | 9 条补测试或补验证任务（1.2、1.4、1.6、1.8、2.6、3.3、3.5、4.3、5.7）；队友验收（7.1） | 否 |
| `establish-course-foundation` | FND、AI、SEC 已实现并有测试；公网部署与容量目标未完成 | 并发认领与停机演练、P95 对照（1.6 至 1.8）；公网 HTTPS（4.2）；容量与 RPO/RTO（4.4）；CI 远端成功、分支保护、红绿 CI 记录（4.7 至 4.9）；镜像检查与多阶段非 root（4.11、4.12）；独立验收（5.1、5.2） | 否 |
| `add-core-teaching-loop` | E1、E3、E4、E5 已实现并有测试 | 补开考窗口测试（1.3）；负例清单复跑（5.2）；互验 E1/E4 与 E3/E5（5.3）；公网复验（5.4，依赖 foundation 的 4.2） | 否 |
| `add-classroom-experience` | 未实现，本学期不交付（E2、E6，E7 只有成绩通知，由 `ux-foundation` 提供） | 全部任务；是否启动由后续学期决定 | 不归档，保持活动 |

不能在本学期内完成的项：公网部署（需要服务器与域名）、容量与 RPO/RTO 目标（需全组确认）、CI 远端运行与分支保护（需仓库所有者与管理员操作）。这些项会让 `establish-course-foundation` 无法完整归档；可选做法是把它们拆成单独的后续 change，再归档已完成部分，由全组在 [docs/decisions.md](../../docs/decisions.md) 中决定。
