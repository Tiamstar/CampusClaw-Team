# MCP：课程数据服务与工具确认

写给要接入外部 MCP 客户端的开发者，以及要理解“AI 调用外部工具前为什么要用户确认”的评审者：本篇覆盖平台作为 MCP 服务端提供的只读课程数据，和平台作为 MCP 客户端调用外部工具时的授权规则。

平台里有两类 MCP，方向相反：

| | 课程数据 MCP（平台是服务端） | 工具 MCP（平台是客户端） |
| --- | --- | --- |
| 入口 | `POST /api/mcp/course-data/` | 课程助手对话里的工具调用 |
| 用途 | 外部客户端读取成绩、测验统计、知识点掌握度 | 助手调用共享 MCP 服务提供的工具（如 `formula_hint`） |
| 授权 | 调用者本人的短期 JWT，每次重查课程成员关系 | 教师把共享工具绑定到课程；每次调用须用户一次性确认 |
| 副作用 | 只读 | 可能有（外部系统决定），所以先确认 |

## 课程数据 MCP

### 协议

- Streamable HTTP 的无状态 JSON 子集：只接受 `POST`，`GET`/`DELETE` 返回 405（`Allow: POST`），不提供 SSE 和服务端通知。
- 支持方法：`initialize`、`ping`、`tools/list`、`tools/call`，以及不执行任何动作的通知（`notifications/initialized` 等，返回 202）。
- 协商版本 `2025-03-26`、`2025-06-18`、`2025-11-25`；`MCP-Protocol-Version` 头不在其中返回 400。`initialize` 请求的版本不被支持时服务端返回 `2025-11-25`。
- 请求体 ≤ 64 KiB（超出 413）；畸形 JSON 返回 Parse error（-32700）；`tools/list` 带 `cursor` 返回 -32602。
- 鉴权用现有短期 JWT（`Authorization: Bearer <access>`，access 有效期 5 分钟），不是共享服务令牌，操作者身份和角色不从工具参数取。过期后按正常登录/刷新流程换新。

### 工具

三个工具都带 `readOnlyHint: true`，输入 schema 是闭合的（`additionalProperties: false`），不接受 SQL、URL、角色或伪造用户身份字段。

| 工具 | 参数 | 调用的计算入口与权限 |
| --- | --- | --- |
| `get_grades` | `course_id` | 与成绩册 GET 相同的 `authorized_grades`；学生只得到本人已发布且来源未失效的快照 |
| `get_quiz_statistics` | `course_id`、`quiz_id` | 仅本课程教师，测验必须属于该课程；与测验统计页同一口径，附修订号和公开状态 |
| `get_knowledge_mastery` | `course_id`，可选 `student_id`、`start`、`end`、`include_unpublished` | 与学情页相同的 `authorized_learning`；学生仅本人已公开评分，窗口 ≤ 366 天、须带时区，默认最近 90 天 |

掌握度、趋势、班级均值的计算规则（窗口 `[start,end)`、60%/80% 阈值、多标签、冻结标签、`data_version` 指纹）以及成绩册规则只在 [grades-and-learning](grades-and-learning.md) 定义，这里不重复。

结果同时给 `content[0].text` 和 `structuredContent`。权限失败是 `isError: true` 且文案统一为“无权查询此数据”，不透露他班是否存在；参数不符合 schema 返回 JSON-RPC -32602。每次 `tools/call` 写一条审计（动作 `mcp.<tool>`，状态 `ok`/`denied`/`invalid`，含耗时），不记录令牌、成绩正文或参数值。

### 响应与时限上限（平台作为客户端）

这些上限由 `mcp_client.py` 对**平台调用外部 MCP 服务**时施加，课程数据 MCP 本身只受上面的 64 KiB 请求限制。

| 项 | 值 |
| --- | --- |
| 单个响应累计解码后字节 | 3 MiB（JSON 与 SSE 共用，超出报错） |
| `tools/call` 总时限 | 55 秒 |
| 其他 RPC 总时限 | 15 秒（持续到来的 SSE 事件不能延长总时限） |
| 发现的工具数量 / 分页 | ≤ 100 个 / ≤ 10 页；名称须匹配 `[a-z][a-z0-9_]{0,59}`，重名报错 |
| 重定向 | 不跟随 |

### 外部客户端连接

- 本机：`http://localhost:5174/api/mcp/course-data/`（Compose 前端 Nginx 的 `APP_PORT`，默认 5174，把 `/api/` 转给后端；后端也直接发布在 `API_PORT`，默认 8001）；Compose 内网地址为 `http://backend:8000/api/mcp/course-data/`，该服务名与端口取自 `docker-compose.yml`。
- 平台不保存用户 JWT，也没有创建长期共享数据访问凭据。`MCPServer.token_env` 只保存环境变量名，不保存令牌值。课程助手的共享工具配置不会自动暴露这个入口。

## 工具 MCP（平台作为客户端）

### 服务器登记

`agent/mcp/`（GET/POST）与 `agent/mcp/{id}/`（GET/POST/DELETE）：仅 `is_staff`、有建课权限或任一课程教师的账号可用，且只能管理自己名下的服务器。

| 规则 | 值 |
| --- | --- |
| 名称 | 匹配 `[a-z][a-z0-9-]{0,59}`；`platform-tools` 为平台保留名 |
| 令牌 | 只填环境变量名，须匹配 `MCP_[A-Z0-9_]+`，令牌原文只写在服务器 `.env` 中 |
| 地址 | HTTP(S)，不含用户名、密码、查询参数和片段；主机必须在 `MCP_ALLOWED_HOSTS` 允许列表内 |
| 连接 | POST `{"action":"connect"|"disconnect"}`；连接即协议握手（`2025-03-26`）并发现工具，失败时记录脱敏错误 |

共享服务（`is_shared`）由平台通过 `bootstrap_tools` 命令登记，目前只有 `platform-tools`（Compose 里的 `campus-tools` 容器，工具：`formula_hint`、`unit_convert`、`learning_checklist`、`python_execute`、`shell_execute`、`browser_open`）。课程助手只能绑定已连接的共享服务，绑定写法 `tool_name@server-name`，对话中的工具名为 `mcp_{服务器ID}_{工具名}`。个人服务器不能用于课程助手。

### 一次性确认

**所有** MCP 工具都先进入确认，包括远端声明了 `readOnlyHint` 的工具：远端注解是自述，不是可信的安全分类。内置的课程检索、PDF/DOCX 生成和技能脚本不在此机制内，沿用各自的授权链路。

规则：

- 待确认记录（`ToolConfirmation`，UUID 主键）绑定用户、对话、课程、课程助手配置版本、工具名与版本、输入 schema、服务器身份（ID、名称、URL、令牌变量名）以及完整参数，并保存它们的 SHA-256 指纹。参数序列化后最多 64 KiB，有效期 5 分钟。
- 同一对话中同一指纹、同一配置版本且仍有效的待确认记录会被复用，不会因模型重复请求而新建。
- 模型流在第一个 `pending` 之后停止本轮及后续工具循环，不把 pending 当作成功。用户确认后，对话里追加一条服务端生成的状态消息，实际返回保存在确认记录里；需要模型解读时由用户再发新消息。
- 确认记录只对所有者可见：教师读不到学生的记录，学生也读不到教师的，均为 404。完整参数和结果用 Vue 转义显示；课程审计只记动作、对象标识、状态和请求号。
- 确认不扩大权限：执行时重新生成当前候选工具集，工具须仍绑定且仍要求确认，服务器定义（URL、工具描述、schema）与记录时的指纹一致。

| 路由 | 方法 | 说明 |
| --- | --- | --- |
| `agent/threads/{thread}/confirmations/` | GET | 所有者私有的最近 30 条，按创建时间倒序；过期状态读取时推导，无写入、无外部调用 |
| `agent/threads/{thread}/confirmations/{uuid}/` | POST | 仅 `{"action":"confirm"}` 或 `{"action":"reject"}`，多余字段 400；对话或记录不属于自己 404 |

### 状态与失败路径

`pending → executing → succeeded | failed`；`pending → rejected`；`pending` 超过 5 分钟读取时显示为 `expired`。

- `confirm`：重新加载候选工具并校验成员、配置版本、服务定义，然后在短事务里 `select_for_update` 认领（`pending → executing`，记录开始时间）；RPC 在事务外执行，总时限 50 秒。两个并发确认只有一个获准，另一个得到 409。
- 认领前的拒绝（已使用、过期、工具不再绑定、配置版本或定义变化）：返回 409，记录保持原状（仍是 `pending`，终将过期）。已使用或过期的确认不能重放。
- 认领后任何失败（RPC 超时、异常、远端 `isError`）：记录置为 `failed` 并保存错误，**不自动重试**；超时与崩溃的结果标为不确定。`executing` 超过 2 分钟，接口返回 `uncertain: true`，界面显示“结果不确定”，不提供重试。
- `reject`：仅 `pending` 可拒绝，否则 409。
- 不保证外部系统副作用恰好一次：确认之后进程崩溃或超时，外部系统可能已执行，也可能没有。要重试必须由用户核对外部状态后发起新的调用。
- 撤权和配置变更在检查点生效，已发出的外部 RPC 无法撤销。

## 配置

`MCP_ALLOWED_HOSTS`（默认 `campus-tools`）、`MCP_CAMPUS_TOKEN`、`MCP_PORT` 见 [configuration.md](../configuration.md)；威胁与控制见 [security.md](../security.md)。迁移：`0021_tool_confirmation`。

## 如何验证

```bash
# 后端：协议与权限、确认的并发与重放（先 make prepare）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_data_mcp core.test_tool_confirmation core.test_learning --noinput

# 前端
cd frontend && npx vitest run tests/toolConfirmations.test.ts

# 用真实模型准备确认夹具（不会自动确认；需 MODEL_PROVIDER 非 mock，且已连接 platform-tools）
docker compose exec backend python manage.py verify_confirmations --real --teacher <教师邮箱> --student <学生邮箱> --output /tmp/confirmation-evidence.json
```

`core.test_tool_confirmation` 覆盖：确认前外部 RPC 零调用、重复 pending 复用、GET 只读、所有者与线程隔离、参数覆盖被拒、取消与过期、配置版本/绑定/schema/描述/地址/共享状态/成员变化、存储参数被改、工具 `isError` 与超时、真实数据库双线程并发、强制模型两次请求仅保存首个 pending。

证据：[reports/review-mcp-confirmation.md](../../reports/review-mcp-confirmation.md)（七类自审）、[reports/confirmation-evidence.json](../../reports/confirmation-evidence.json)（确认前）、[reports/confirmation-after.json](../../reports/confirmation-after.json)（确认后）。

## 已知限制

- 确认历史只展示最近 30 条，没有分页和通知推送。
- 工具返回的是原始 JSON，数学提示等结果不会自动生成模型解读。
- 只实测过无外部写入的 `formula_hint`；真实写操作、RPC 之后进程崩溃、外部系统自身的幂等性没有做破坏性测试。
- 课程数据 MCP 不提供 SSE、会话和 `listChanged` 通知，客户端需要自行刷新工具列表。
- `readOnlyHint` 的工具也要确认，对只读工具来说多一步点击；这是为了不依赖远端自述。
