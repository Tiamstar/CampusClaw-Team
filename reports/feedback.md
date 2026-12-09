# 使用者反馈

3 名使用者各完成一次完整会话（2026-12-08）：教师、A 班学生、B 班学生。他们用各自的账号通过 HTTP 接口操作运行中的系统，走四步演示，再试越权和异常输入。每条记录有会话标识（`X-Request-ID`）、接口、返回、期望和差异。

| 编号 | 角色 | 走通 | 发现 | 原始记录 |
| --- | --- | --- | --- | --- |
| U1 | 教师（课程 A、B） | 登录、上传讲义、发布作业、助手问答、提交列表、审计事件 | 5 | [teacher.md](feedback/teacher.md) |
| U2 | A 班学生 | 登录、看讲义、提交作业得 202 并轮询到 succeeded、同键重放 200、越权被拒 | 6 | [student-a.md](feedback/student-a.md) |
| U3 | B 班学生（外班） | 登录、提交作业、外班越权探测、异常输入 | 7 | [student-b.md](feedback/student-b.md) |

## 四步演示

| 步骤 | 走查时 | 修复后 |
| --- | --- | --- |
| 1 登录取令牌 | 200 | 200 |
| 2 提交作业返回 202 与任务标识 | 202 | 202 |
| 3 轮询 pending → running → succeeded | pending 与 succeeded 可见；running 仅 3 ms，轮询采不到 | 不变，由后台单元回归断言 running |
| 4 外班查别班讲义得 404 | 讲义文件 404，课程信息和作业 403（可探测存在性） | 全部 404，且与不存在的资源响应一致 |
| 讲义检索命中并带来源 | 未能验证：默认配置下索引全部失败 | 通过：讲义索引为 ready，检索命中并带来源 |

修复后的四步演示已经从公网地址走通，输出见 [public-deployment.md](public-deployment.md)。

## 发现与处理

| # | 发现 | 来源 | 处理 | 回归 |
| --- | --- | --- | --- | --- |
| F1 | 默认配置（mock 模型、未配置嵌入服务）下所有讲义索引以 `dependency_failed` 失败，检索不到内容 | U1、U2、U3 | **已修复**：mock 模式下用确定性哈希向量建索引；配置了真实模型却缺嵌入服务时仍然报错，不静默降级 | `core.test_mock_embedding` |
| F2 | 同一课程里检索 `keyword` 返回 200、默认 `hybrid` 返回 503，学生看不懂原因 | U1、U2、U3 | **已修复**：`hybrid` 在嵌入服务不可用时降级为关键字检索；`vector` 仍返回 503 | `core.test_mock_embedding` |
| F3 | 检索参数含 NUL 字符返回 500 | U3 | **已修复**：返回 400“检索内容含有不支持的字符” | `core.test_baseline_security` |
| F4 | 教师可发布截止时间在过去的作业；没有删除资料和作业的接口 | U1 | **已修复**：创建时 `due_at` 须晚于当前时间；教师可 `DELETE` 作业（已有提交返回 409）和资料（有排队或运行中的索引任务、被图谱引用时返回 409）。删除只有接口，前端还没有按钮 | `core.test_content_management` |
| F5 | 外班访问时，存在的他班资源与不存在的资源可以区分（403 对 404、文案不同） | U2、U3 | **已修复**：非课程成员按 ID 访问一律 404，响应体固定为 `{"error":"资源不存在或无权访问"}`；课程成员但角色不够仍是 403 | `core.test_error_contract` |
| F6 | 404、JSON 解析错误、令牌无效返回英文默认文案并带内部模型名 | U2、U3 | **已修复**：所有 DRF 错误转为固定中文，`/api/` 下的 404 与 500 返回 JSON | `core.test_error_contract` |
| F7 | 错误体键不一致（`error` 与 `detail` 混用） | U2、U3 | **已修复**：统一输出 `error` | `core.test_error_contract`、`frontend/tests/apiError.test.ts` |
| F8 | [docs/api.md](../docs/api.md) 缺请求体字段，调用方只能猜；教师用了不存在的 `use_knowledge`，被静默忽略 | U1、U2 | **已修复**：api.md 新增“常用请求体”一节 | — |
| F9 | 助手在演示模式下对任何问题返回同一段模板，无法据此验收“未命中不伪造” | U1 | 不是缺陷：回复开头明示“演示模式”。“未命中不伪造”由检索接口的固定文案和后端用例验证 | — |
| F10 | 附件类型被拒时没列出支持的格式；`allowed_extensions` 为空数组语义不清 | U1、U2 | **已修复**：文案列出支持的格式；详情新增 `effective_extensions`、`extensions_restricted` | `core.test_content_management` |
| F11 | 作业列表没有“已截止”标记，只有提交时才得到 403 | U2 | **已修复**：列表和详情返回 `is_closed`、`is_past_due`，前端显示“已截止”并禁用提交 | `core.test_content_management`、`frontend/tests/assignmentClosed.test.ts` |
| F12 | `materials/{id}/preview/` 在索引失败时 404，`files/{id}/preview/` 返回 200 | U2 | 不是缺陷：前者是文本索引预览，没有索引就没有内容，文案可读；后者是原文件预览 | — |
| F13 | 超长 URL 返回带版本号的 nginx 默认 414 页；非整数路径参数返回 Django 默认 404 页 | U3 | **已修复**：`server_tokens off`；414、400、413、502–504 和 `/api/` 的 404 返回 JSON | nginx 配置，`nginx -t` 与 curl 手工验证，无自动用例 |

没有发现：SQL 注入迹象（`' OR 1=1; DROP TABLE …` 检索后课程功能正常）、`<script>` 反射（返回体不回显输入）、学生越权写入（创建作业、上传讲义、改助手配置、读审计、重建索引、批改均 403）。

遗留的小问题：学生提交与教师删除作业同时发生时，极端情况下可能触发外键错误（500），没有处理；删除功能在前端还没有入口。

## 说明

三位使用者是 AI 代理扮演的，不是真人：它们用真实账号、真实接口操作运行中的系统，记录里的请求和返回都是实际发生的，但没有操作浏览器界面，也没有手机端。课程要求的真实使用者反馈目前没有。
