# baseline-delivery Specification

## Purpose
规定第一版基座的可交付底线：导入源码可追溯到固定提交，空环境能一键生成配置并启动，Agent 接口拒绝非法请求并在工具执行时复查课程授权，统一检查命令在失败时返回非零退出码并留下可复查的结果，演示模式（mock 模型、无嵌入服务）下讲义也能建索引并带来源检索。后续所有 change 都在这条基线上叠加，基线本身可以用测试和命令判定通过与否。

## Requirements

### Requirement: BASE-001 来源与可重复运行

项目 SHALL 记录导入源码的完整提交号和技术栈，并提供从空环境生成配置、构建、迁移与启动的可执行步骤；验收夹具 SHALL 仅在操作者显式选择且数据库为空时导入。

#### Scenario: 独立本地启动
- **GIVEN** 已安装 README 中的依赖，工作目录没有 `.env` 与数据库
- **WHEN** 执行 `python scripts/setup_local.py`，再执行 `docker compose up -d --wait`
- **THEN** 生成随机本地凭据，后端完成迁移，`GET /health/` 返回 200 且 `database` 为 `ok`

#### Scenario: 已有配置不被覆盖
- **GIVEN** 工作目录已有 `.env`
- **WHEN** 再次执行 `python scripts/setup_local.py`
- **THEN** 原 `.env` 内容保持不变

#### Scenario: 依赖不可达
- **GIVEN** 数据库不可达
- **WHEN** 请求 `GET /health/`
- **THEN** 返回 503，响应体不含数据库异常原文；`GET /health/live/` 仍返回 200

#### Scenario: 空库导入合成夹具
- **GIVEN** 已迁移的空数据库，环境变量 `ACCEPTANCE_FIXTURE_PASSWORD` 为强密码
- **WHEN** 执行 `python manage.py seed_acceptance --allow-synthetic-fixtures`
- **THEN** 创建课程 A、B 及各自隔离的教师与学生，输出的导入清单不含密码，导入过程不调用外部模型与邮件

#### Scenario: 缺少显式选择、弱密码或库非空
- **GIVEN** 命令缺少 `--allow-synthetic-fixtures`，或密码为空或为弱密码，或数据库已有账号而无导入回执
- **WHEN** 执行导入命令
- **THEN** 命令以错误退出，不写入任何用户、课程或回执，错误信息不回显密码

#### Scenario: 重复或并发导入
- **GIVEN** 同一版本夹具已导入，或两个导入进程同时执行
- **WHEN** 再次执行导入命令
- **THEN** 数据库中只存在一套夹具和一份回执，第二次返回原导入清单且 `reused` 为 true，已有密码、课程名等人工修改保持不变

#### Scenario: 导入中途失败
- **GIVEN** 导入过程中抛出业务错误
- **WHEN** 命令退出
- **THEN** 数据库中无部分写入的用户，也无导入回执

### Requirement: BASE-002 请求与工具授权边界

系统 SHALL 在 Agent 业务处理前拒绝非法 JSON，仅允许 POST 触发索引重建，在每次工具执行时重新验证线程所有权与课程成员资格，检索参数含 NUL 字符时返回 400 而非 500，并为被拒绝的请求留下审计记录。

#### Scenario: 非法请求体
- **GIVEN** 用户已登录
- **WHEN** 向 `POST /api/agent/threads/` 发送 JSON 数组、`null` 或损坏的 JSON
- **THEN** 三种请求均返回 400，且 `AgentThread` 表中没有新增记录

#### Scenario: 成员资格撤回后工具被拒
- **GIVEN** 用户已在课程内发起对话，随后课程成员关系被删除
- **WHEN** 已准备好的工具 `list_course_materials` 开始执行
- **THEN** 抛出 `PermissionError`，工具未返回任何课程资料

#### Scenario: GET 触发索引重建
- **GIVEN** 教师已登录
- **WHEN** 以 GET 访问 `/api/courses/{id}/knowledge/reindex/`
- **THEN** 返回 405，索引函数未被调用

#### Scenario: 越权与匿名请求留痕
- **GIVEN** 学生角色用户，或未登录的调用方
- **WHEN** 学生 POST 教师接口 `/api/courses/{id}/assignments/`，或匿名 GET `/api/me/`
- **THEN** 分别返回 403 与 401，响应头含 `X-Request-ID`，`AuditEvent` 中存在同请求号记录：403 记录含操作人和状态，匿名记录的 `actor_id` 为空，两者都不含请求体内容

#### Scenario: 检索参数含 NUL 字符
- **GIVEN** 课程成员已登录
- **WHEN** 请求 `GET /api/courses/{id}/knowledge/search/`，`q` 含 NUL 字符（`ab\x00c`），`mode` 分别为 `keyword` 与 `hybrid`
- **THEN** 两种模式均返回 400，响应 `error` 为“检索内容含有不支持的字符”，不返回 500

### Requirement: BASE-003 检查与交付冒烟

项目 SHALL 提供功能检查与安全检查命令，任一步骤失败即以非零退出码停止；交付冒烟 SHALL 在独立 mock 环境验证登录、权限、SSE 与 MCP 写入确认，且证据不含密码与令牌。

#### Scenario: 执行检查
- **GIVEN** 测试依赖、空测试数据库与 Gitleaks 可用
- **WHEN** 执行 `python scripts/check.py` 与 `python scripts/check.py --security`
- **THEN** 前者依次运行脚本测试、迁移漂移检查、后端测试、前端测试与构建，后者依次运行密钥扫描与依赖审计，两者退出码均为 0

#### Scenario: 用例失败即停止
- **GIVEN** 某条回归的实际结果违背断言
- **WHEN** 运行 `python scripts/check.py`
- **THEN** 退出码非零，后续步骤不再执行

#### Scenario: 冒烟前置条件不满足
- **GIVEN** 未指定 `--retain-fixtures`、证据文件已存在，或后端不是 mock 模型
- **WHEN** 运行 `python scripts/smoke.py`
- **THEN** 命令在创建任何业务数据前退出，不覆盖已有证据文件

#### Scenario: 当前版本交付冒烟
- **GIVEN** 独立 mock 环境与 MCP、隔离执行服务就绪，指定新的证据文件路径
- **WHEN** 执行 `python scripts/smoke.py --sandbox --retain-fixtures --output <新文件>`
- **THEN** 登录、权限拒绝与 SSE 通过；MCP 工具调用先为待确认，所有者显式确认后执行一次；他人确认、改参与重放均被拒绝
- **AND** 凭据只通过标准输入传递，证据文件中没有密码与令牌

### Requirement: BASE-004 演示模式讲义检索

在 `MODEL_PROVIDER` 为 `mock` 且未配置嵌入服务时，系统 SHALL 用确定性的哈希向量完成讲义索引，使空环境可以走通“上传、建索引、带来源检索”；嵌入服务不可用时，混合检索 MUST 降级为关键字检索；关键字检索 MUST 对短中文查询提供子串兜底，且 `%`、`_` 按字面匹配；未命中时 MUST 如实报告而不是编造。配置了真实模型提供方却缺嵌入服务时 MUST 仍然失败，不得静默使用演示向量。

#### Scenario: 无嵌入服务时讲义建索引成功
- **GIVEN** `MODEL_PROVIDER` 为 `mock`，嵌入服务地址、密钥与模型均为空，任课教师上传一份 `.md` 讲义（返回 202）
- **WHEN** 索引任务执行
- **THEN** 任务状态为 `succeeded` 且 `error_code` 为空，该资料的片段状态为 `ready`
- **AND** 同一文本两次生成的向量完全相同，模型名为 `mock-hash-2048`，维度 2048、范数为 1，内容重叠的文本之间相似度高于无关文本

#### Scenario: 短中文查询命中并带来源
- **GIVEN** 已索引含“量子退火实验课讲义”的资料
- **WHEN** 以 `q=量子退火`、`mode` 为 `keyword` 与 `hybrid` 检索
- **THEN** 两种模式均返回 200，首条命中的 `material_id` 为该资料且含 `download_url`

#### Scenario: 未命中不编造
- **GIVEN** 已索引同一份讲义
- **WHEN** 以 `q=太阳系有几颗行星`、`mode=keyword` 检索
- **THEN** `hits` 为空列表，`answer` 为非空的未命中说明

#### Scenario: 通配符按字面匹配
- **GIVEN** 已索引正文为“普通文本 abc 没有百分号”的资料
- **WHEN** 关键字检索 `%`、`_`、`%%`、`a_c`
- **THEN** 四个查询均返回空结果

#### Scenario: 嵌入服务不可用时混合检索降级
- **GIVEN** 向量检索抛出“未配置嵌入模型服务”
- **WHEN** 以 `hybrid` 与 `vector` 模式分别检索 `量子退火`
- **THEN** `hybrid` 返回关键字命中的结果；`vector` 抛出错误（接口层状态 503），不返回结果

#### Scenario: 真实提供方缺嵌入服务仍失败
- **GIVEN** `MODEL_PROVIDER` 为 `openai`，嵌入服务未配置
- **WHEN** 生成嵌入向量
- **THEN** 抛出“未配置嵌入模型服务”错误，不使用演示向量；索引任务以 `dependency_failed` 失败
