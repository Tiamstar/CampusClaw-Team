# math-display Specification

## Purpose
让聊天回复、历史回复与技能说明中的 LaTeX 公式以可读的数学形式显示，同时保证渲染过程不会执行脚本或可信命令。目的是教师与学生讨论数学问题时无需阅读 LaTeX 原文，而流式输出中尚未完成的公式不会破坏页面。

## Requirements

### Requirement: SM-004 安全数学展示

系统 SHALL 在历史回复与流式回复共用的 Markdown 渲染中支持 `$…$`、`$$…$$`、`\(…\)`、`\[…\]` 公式（含矩阵与多行对齐推导），行内代码、代码块与转义美元符号 MUST 保持原文；未闭合公式 MUST 作为文本显示，错误公式 MUST NOT 阻断整条回复；渲染 MUST 禁用可信命令并保留 HTML 净化。

#### Scenario: 常见公式渲染
- **GIVEN** 回复含分数、根号、矩阵、`aligned` 多行推导或独立成行的 `$$` 块
- **WHEN** 渲染 Markdown
- **THEN** 输出含 `.katex` 与 `math` 节点

#### Scenario: 代码与货币保持原文
- **GIVEN** 回复含行内代码 `` `$x$` ``、代码块内的 `\[x\]` 与文本 `\$5`
- **WHEN** 渲染 Markdown
- **THEN** 无 `.katex` 节点，行内代码内容仍为 `$x$`，文本含 `$5`

#### Scenario: 流式未闭合公式
- **GIVEN** 流式输出到 `推导 \[\frac{x}{2}` 尚未出现结束分隔符
- **WHEN** 渲染当前内容
- **THEN** 无 `.katex` 节点且文本原样显示；补全 `\]` 后出现 `.katex` 节点；仅有 `$$x` 的内容同样原样显示

#### Scenario: 错误公式与恶意输入
- **GIVEN** 回复含 `$\frac{1}{$`、`\href{javascript:alert(1)}{click}`、`\htmlClass{evil}{x}` 与 `<img src=x onerror=alert(1)>`
- **WHEN** 渲染 Markdown
- **THEN** 错误公式显示 `.katex-error` 块；输出不含 `script`、`img`、`iframe`、`.evil`、`onclick`、`onerror` 属性以及 `javascript:` 链接
