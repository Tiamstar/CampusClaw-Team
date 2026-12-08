# security-hardening Specification

## Purpose
限制认证接口的暴力尝试，防止学生通过成员列表获取同学邮箱，保证只读接口不产生业务写入，并给 MCP 外部服务的响应大小与耗时设定硬上限。目的是让登录、验证码、助手配置、成员列表与 MCP 调用这几个入口在被滥用或依赖异常时仍然可控，限制值可由测试直接判定。

## Requirements

### Requirement: SM-001 共享认证限流

系统 SHALL 对登录按 IP 每分钟 20 次、按规范化邮箱每 15 分钟 10 次限流，对验证码接口按 IP 与按邮箱每小时各 10 次限流（匿名与已登录用户均适用）；计数 MUST 在多进程间共享，MUST 只保存身份的 HMAC；超限 MUST 返回 429 与 `Retry-After`。

#### Scenario: 邮箱额度跨客户端共享
- **GIVEN** 同一邮箱（大小写与首尾空白不同）从 10 个不同 IP 各尝试登录一次，均返回 400
- **WHEN** 第 11 次尝试来自又一个新 IP
- **THEN** 返回 429

#### Scenario: IP 额度跨邮箱共享
- **GIVEN** 同一 IP 用 20 个不同邮箱各尝试登录一次，均返回 400
- **WHEN** 该 IP 用第 21 个邮箱再次尝试
- **THEN** 返回 429，响应含 `Retry-After`

#### Scenario: 已登录用户同样受验证码限流
- **GIVEN** 已登录学生连续 10 次请求验证码（邮箱非法，返回 400）
- **WHEN** 第 11 次请求
- **THEN** 返回 429

#### Scenario: 并发请求共享额度
- **GIVEN** 邮箱额度为 3，6 个线程并发发出同一邮箱的 12 次尝试
- **WHEN** 全部请求完成
- **THEN** 恰好 3 次被允许

#### Scenario: 计数不含身份且到期恢复
- **GIVEN** 已有若干登录尝试
- **WHEN** 检查 `AuthRateLimit` 表的 `key`，再把所有计数改为已超限且已过期后重试
- **THEN** 每个 `key` 为 64 位十六进制串且不含 `@`；过期后同一邮箱的下一次尝试返回 400 而非 429

### Requirement: SM-002 只读配置与成员隐私

系统 SHALL 保证课程助手配置的 GET 不创建任何业务记录，无记录时返回内存默认值；PUT MUST 仅任课教师可调用并按 `revision` 持久化；成员列表 MUST 仅向任课教师返回邮箱，非课程成员 MUST 被拒绝。

#### Scenario: 学生读取不产生记录
- **GIVEN** 课程尚无助手配置，学生已登录
- **WHEN** 学生两次 `GET /api/courses/{id}/assistant/`
- **THEN** 均返回 200，`CourseAssistantConfig` 与旧的 `AssistantConfig` 表均无新增记录

#### Scenario: 学生不能写配置
- **GIVEN** 同一学生
- **WHEN** `PUT /api/courses/{id}/assistant/` 提交合法 `revision` 与 `template`
- **THEN** 返回 403，数据库仍无配置记录

#### Scenario: 教师保存配置
- **GIVEN** 任课教师，`revision` 为 0
- **WHEN** `PUT` 提交 `template` 为 `saved`
- **THEN** 返回 200，`CourseAssistantConfig.template` 为 `saved`，旧的 `AssistantConfig` 表无记录

#### Scenario: 成员邮箱按角色返回
- **GIVEN** 课程含一名教师与一名学生
- **WHEN** 学生与教师分别 `GET /api/courses/{id}/members/`
- **THEN** 学生得到的每一行均无 `email` 字段，教师得到的每一行均含 `email`

#### Scenario: 非成员读取成员列表
- **GIVEN** 不属于该课程的已登录用户
- **WHEN** `GET /api/courses/{id}/members/`
- **THEN** 返回 404，响应体固定为 `{"error": "资源不存在或无权访问"}`，不含任何成员信息，与不存在的课程相同

### Requirement: SM-003 有界 MCP 响应

系统 SHALL 在 SSE 分行与 JSON 解析之前，按解码后的响应字节累计，超过 3 MiB 即停止读取并返回明确失败；整个 `tools/call` MUST 在 55 秒内结束，其他 RPC MUST 在 15 秒内结束，持续事件 MUST NOT 延长总时限。

#### Scenario: 超长单行与累计超限
- **GIVEN** 字节上限被设为 64
- **WHEN** MCP 响应分别为一行 65 字节的 `data:`、10 个仅含注释的 keepalive 事件累计超限、65 字节且无换行的内容
- **THEN** 三种情况均抛出含 `3 MB` 的错误，不返回部分结果

#### Scenario: 持续滴流
- **GIVEN** RPC 时限被设为 0.03 秒，服务每 0.01 秒发送一个 keepalive 事件共 20 个
- **WHEN** 客户端调用 `tools/list`
- **THEN** 抛出含 `总时限` 的错误

#### Scenario: 正常响应仍可解析
- **GIVEN** 响应被拆成单字节块，含多字节中文与 CRLF 行结束符，或为普通 JSON
- **WHEN** 客户端读取响应
- **THEN** 解析出 `result` 为 `数学`（SSE）或 `{}`（JSON）
