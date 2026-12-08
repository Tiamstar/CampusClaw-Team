# 审核记录 00：基础版代码审核（历史基线）

2026-11-04 对从个人项目导入的基础版（BASE-001 至 BASE-003，见 [import-personal-baseline](../openspec/changes/archive/2026-12-08-import-personal-baseline/proposal.md)）做的七类审核。它在导入时一次性入库（`edb7b72`、`6883d5d`），没有对应的单个修复提交；后续的逐项审核记录从 [review-01](review-01.md) 开始。

| 项 | 内容 |
| --- | --- |
| 审核日期 | 2026-11-04 |
| 手段来源 | AI 自审（Codex）+ 脚本（后端回归、依赖与密钥扫描） |
| 对应脚本记录 | 红绿结果见 [security-fix-log.md](security-fix-log.md) 与 [gate-red-green.md](gate-red-green.md) 的"历史"一节 |

## 审核条目

| 手段 | 查了什么 | 判据 | 结果 |
| --- | --- | --- | --- |
| AI 自审 | 需求覆盖：BASE-001 至 BASE-003、课程第 9/10 课 | 范围内条目均有实现 | 基础交付已实现，其余课程差距见 [report.md](../report.md) |
| AI 自审 | 一致性：固定源码、技术栈、Course/Membership 语义、README 启动配置 | 文档与实际运行一致 | 一致 |
| 脚本 | 失败路径：非对象 JSON、GET 触发索引、数据库故障、撤权、匿名与角色拒绝 | 各返回 400/405/503/PermissionError/401/403 并留审计 | 回归通过（前后对照见 security-fix-log.md） |
| AI 自审 | 查询性能：检索 SQL 参数化，限定课程与 LIMIT；新增审计写入 | 无拼接 SQL，有范围限制 | SQL 通过；审计写入容量当时未测，后由 [bench.md](bench.md) 补压测 |
| AI 自审 | 重复逻辑：工具权限在 `ToolRegistry` 统一检查，请求审计走共同中间件 | 无分散的权限判断 | 通过 |
| 脚本 | 漏洞风险：密钥、依赖、文件访问、Markdown、管理后台 CSRF | gitleaks 0 命中，pip-audit/npm audit 无严重、高危 | 严重与高危已处置，剩余 7 项中危开发依赖后经 [dependency-refresh.md](dependency-refresh.md) 清零 |
| AI 自审 + 脚本 | 高风险场景：工具准备后撤权、作业版本唯一约束与事务、数据库就绪失败 | 撤权被拒并审计；原事务和唯一约束保留 | 撤权有专门回归；并发作业与持久化任务当时未覆盖，后补于 [risk-concurrency.md](risk-concurrency.md)、[review-04](review-04.md) |

## 人工确认与交叉评审

- 人工确认补的用例或规则：无单独记录。
- 交叉评审：导入当时无。

## 状态

历史记录，范围限于本地第一版基座。
