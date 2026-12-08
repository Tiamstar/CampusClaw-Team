# 接入与验证课程底座

## Why

任课教师和学生需要一个按班级隔离的教学平台：教师上传讲义、配置助手、发布作业，学生在本班范围内检索、提问、交作业并看到批改。课程要求保留讲义、助手、作业三条主路径和五项 AI 能力（模型调用、RAG、智能体、技能、MCP），并要求有安全、审计、可重复部署的证据。

底座来自个人项目 v0.1.0（见 [基线记录](../../../docs/history/baseline-v0.1.0.md)）。如果不把"复用"写成逐条可判定的契约，后续测验、论坛、成绩册等模块会建在未验证的权限与异步任务之上。

## What Changes

- 逐条核对并补强身份与班级成员授权、讲义入库与带来源检索、助手配置与对话、作业批改与错题闭环（`course-core`）。
- 约束模型网关、RAG、可取消智能体、技能、MCP 确认和技能运行监控（`ai-platform`）。
- 约束文件与富文本安全、审计字段、注入/XSS/CSRF 反例、HTTPS 部署、性能与恢复证据、CI 门禁和容器交付（`delivery-security`）。
- 新增异步三判据（停消费者、恢复、重复投递）、审计七列、CI 门禁与容器交付四组此前未写入规约的要求。

## Non-goals

- 不重写课堂底座，也不引入第二套身份或权限系统。
- 不做测验、论坛、成绩册、知识图谱（见 [add-core-teaching-loop](../add-core-teaching-loop/proposal.md)）。
- 不做签到、阅读笔记、公告日历（见 [add-classroom-experience](../add-classroom-experience/proposal.md)，本学期不交付）。
- 不迁移无授权的真实教学数据；不接入校园统一认证、支付或其他校园运营功能。
- 不承诺本 change 内冻结并发容量、RPO/RTO；公网部署作为附加项单独记录状态（见 DLV-001、DLV-002 与 tasks.md）。

## Capabilities

### New Capabilities

- `course-core`：登录、课程成员、讲义、助手配置、作业错题闭环、异步任务三判据。
- `ai-platform`：模型网关、RAG、可取消智能体、技能启停、MCP 确认、技能运行监控、私有解题引导。
- `delivery-security`：班级隔离、文件与富文本安全、审计、反例回归、HTTPS、性能与恢复、CI 门禁、容器交付。

### Modified Capabilities

无。仓库的 `openspec/specs/` 还没有生效规约，以上均为新增。后续 change 对本 change 行为的修改以引用方式记录（例如 [homework-review](../homework-review/proposal.md) 补充作业预览与授权）。

## Impact

- 代码：`backend/core/` 的认证、课程、资料索引、助手、作业、审计与 MCP 模块；`backend/campus/settings.py`；`docker-compose.yml`、`deploy/`、`.github/workflows/baseline.yml`、`scripts/`。
- 接口：[docs/api.md](../../../docs/api.md) 中认证、课程、资料、作业、助手、`/api/agent/*`、`/api/courses/<id>/audit-events/`。
- 数据：迁移 0001–0009（底座与审计）、0016–0018（课程助手配置、索引任务、作业 AI 任务）、0019–0024（技能监控、确认、耗时、持续告警）、0033–0034（提交异步受理）；见 design.md 迁移计划。
- 下游：add-core-teaching-loop 与所有后续 change 依赖本 change 的授权链和任务模式。
- 风险：后端镜像为单阶段、以 root 运行；CI 从未在远端成功运行；公网部署未做。详见 design.md「Risks / Trade-offs」，对应任务在 tasks.md 保持未勾选。
