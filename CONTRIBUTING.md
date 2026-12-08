# 贡献指南

写给要改代码、规约或文档的组员：一项变更从提出到合入怎么走。门禁、红线、七类核查表、证据规则和数据与密钥规则只在 [AGENTS.md](AGENTS.md) 定义，这里不重复。

## 一项变更的流程

| 步骤 | 内容 |
| --- | --- |
| 1 提出 | 在 `openspec/changes/<change>/` 写 proposal、design、tasks、specs；一句话说清用户与痛点，列出非目标 |
| 2 评审规约 | 另一名成员确认范围、依赖与验收方式；通过前不写实现 |
| 3 实现 | 按 `tasks.md` 开发并自测；契约变化先改规约，AI 不得自行扩大范围 |
| 4 自审与门禁 | 按 AGENTS.md 的七类核查表自审，跑 `make check`、`make check-security` |
| 5 交叉评审 | 开 PR，由另一名成员评审并在 `reports/review-*.md` 登记 |
| 6 验收与归档 | 非主实现者按 [docs/acceptance.md](docs/acceptance.md) 在独立环境验收；全部任务通过后 `openspec archive`，规约并入 `openspec/specs/`，change 原件移到 `openspec/changes/archive/`；已归档的规约要改动时新建 change，不直接改 `openspec/specs/` |

状态以 `tasks.md` 的勾选和 `evidence:` 为准，不在 proposal 中写“已实现”。

## 分支与 PR

- 从 main 切出分支，命名 `<成员>/<主题>`（如 `li-feifan/documentation-refresh`）；不直接 push main，不 force push。
- 提交信息格式：`docs: ...`、`feat(quiz): ...`、`fix(gradebook): ...`、`test: ...`。文档、代码和证据可分小提交，但验收必须固定到可识别的提交号。
- PR 使用 [模板](.github/PULL_REQUEST_TEMPLATE.md)，写明 Requirement ID、AI 使用说明、七类核查结果、证据路径和命令退出码。
- 作者不得合入自己的 PR；评审人写明查了什么、结论（可用、待修改、风险无效），并与 PR 评审记录一致。
- 未执行的检查写“未执行”；测试替身与真实服务分开标注。

## OpenSpec 约定

标准与 [openspec/config.yaml](openspec/config.yaml) 一致，细则如下。

| 文件 | 必须包含 |
| --- | --- |
| `proposal.md` | Why（用户与痛点）、What Changes、**Non-goals**、Capabilities（New 与 Modified，目录名与 `specs/` 一致）、Impact |
| `design.md` | Context、Goals / Non-Goals、Decisions（附备选方案）、Risks / Trade-offs、Migration Plan、Open Questions；班级隔离写明在服务端校验，列表与按 ID 访问都校验；涉及上传或异步时写清事务边界与幂等键 |
| `specs/<capability>/spec.md` | **Purpose** 段，然后 `## ADDED Requirements`（修改已归档规约时用 `MODIFIED` / `REMOVED`） |
| `tasks.md` | 分节清单；每条带 Requirement ID 和 **`verify:`**（可实际执行的命令）；末节为 `openspec validate <change> --strict` |

- `### Requirement: ID 名称` 使用 SHALL / MUST，至少一个 `#### Scenario:`，用 GIVEN / WHEN / THEN；必须含权限或失败路径（403/404、400、409、依赖失败、回滚）。
- 判据：只看这份 spec，能否判定通过或不通过。避免“体验良好”“系统智能”这类不可检验的描述。
- 复选框 `- [ ]` 只在 `verify:` 跑过且 `evidence:` 指向测试或报告后勾选。
- 约定写进规约文件，不留在聊天记录里。

```sh
npx --yes --package=@fission-ai/openspec@1.15.0 openspec list
npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive
```

需要 Node.js 20.19 以上；首次执行会获取固定版本工具。

## 其他

- 修改后端或前端前先读 [backend/AGENTS.md](backend/AGENTS.md)、[frontend/AGENTS.md](frontend/AGENTS.md)。
- 本仓库尚未选定开源许可证；引入第三方内容前先核对来源与许可，并经组员确认。
