# delivery-security Specification

## Purpose
约束 CampusClaw 的安全控制和可交付性：班级与对象级隔离、文件与富文本安全、操作审计字段、SQL/XSS/CSRF 反例回归，以及从干净环境启动、HTTPS、性能与恢复演练、CI 门禁和容器交付。目标是让评审人用仓库中的命令和阈值判定"是否安全、能否重复部署、门禁是否真正拦截"，而不是依赖口头说明。

## Requirements

### Requirement: SEC-001 全链路隔离与最小权限

系统 SHALL 在 API、文件下载、异步 worker、检索、导出、统计和 MCP 各层执行课程与对象级权限，列表接口与按 ID 访问接口都 MUST 校验；学生 MUST 只能访问自己的答案、成绩和私有学习记录。

#### Scenario: 他班成员替换资源标识
- **GIVEN** 课程 A 的作业提交文件、索引任务、成绩册、成员列表和提交任务
- **WHEN** 课程 B 成员（非课程 A 成员）以这些 ID 请求对应接口
- **THEN** 一律返回 404，响应体与访问不存在的 ID 完全相同（见 SEC-005），不含课程 A 的内容与计数；撤销成员资格后同理返回 404

#### Scenario: 同班学生横向越权
- **WHEN** 同班学生 S_A2 下载 S_A1 的提交附件、查询 S_A1 的提交任务、读取成绩册或他人的复习计划
- **THEN** 附件与复习计划返回 403（同课程成员但非所有者），提交任务返回 404，成绩册只含自己的已发布行

#### Scenario: 权限在后台执行时重新校验
- **WHEN** 教师在任务入队后、worker 执行前被移出课程
- **THEN** worker 不调用模型也不写结果，任务状态为 failed

### Requirement: SEC-002 文件与富文本安全

系统 SHALL 在上传时校验扩展名白名单、大小和归属，预览输出 MUST 转义，解析任务 MUST 有总时限，富文本渲染 MUST 去除可执行脚本。扩展名白名单：doc、docx、pdf、zip、xls、xlsx、ppt、pptx、txt、md、csv、png、jpg、jpeg、webp；单文件 1 字节至 50 MB；作业提交最多 10 个附件、合计不超过 50 MB、文字不超过 50000 字。

#### Scenario: 合法上传与受限下载
- **WHEN** 教师上传白名单内的讲义，学生提交白名单内的作业附件
- **THEN** 文件记录绑定课程与上传者；本班成员可下载讲义；作业附件仅本人与任课教师可下载

#### Scenario: 非法文件
- **WHEN** 上传扩展名为 `.exe` 的文件，或超过大小上限的文件，或空文件
- **THEN** 返回 400 且不创建文件记录

#### Scenario: 预览不执行内容
- **GIVEN** 内容为 `<script>alert(1)</script>` 的 `.txt` 与同样文字的 `.docx`
- **WHEN** 成员请求预览
- **THEN** 响应含 `&lt;script&gt;` 而不含 `<script>`；`.zip` 预览返回 415，损坏的 pdf/docx 返回 422

#### Scenario: 解析超时
- **WHEN** 索引任务的解析耗时超过总时限
- **THEN** 任务状态为 failed，`error_code` 为 `timeout`，不写入任何片段

#### Scenario: 前端富文本渲染
- **WHEN** 论坛帖子、助手输出或题干含 `<script>`、`<iframe>`、`onerror` 属性或 `javascript:` 链接
- **THEN** 渲染结果的 DOM 中不存在这些可执行节点，代码块按原文显示，数学公式正常渲染

### Requirement: SEC-003 关键操作审计与隐私

系统 SHALL 为每个 `/api/` 请求（包括 401、403、404 的被拒请求）写入一条审计记录，业务动作另写审计；审计 MUST 包含七项信息：操作人（`actor_id`）、时间（`created_at`）、类型（`action`）、对象（`object_ref`）、结果状态（`status`）、技能标识（`skill_id`）、用量与耗时（`tokens`、`duration_ms`）；并含 `request_id`。审计 MUST NOT 保存请求体、密码、令牌或模型正文。评分改动 MUST 另存旧值之外的修订记录（修订号、分数、操作人、原因、来源草稿）。

#### Scenario: 七项信息齐备
- **WHEN** 学生登录后提交作业，worker 处理该提交，随后一次模型调用完成
- **THEN** 登录与提交请求各有一条审计，含 `actor_id`、`created_at`、`action`、`object_ref`、`status`、`duration_ms`；`submission.process` 行的 `request_id` 等于受理响应的 `X-Request-ID`
- **AND** `model.call` 行含 `skill_id` 与 `tokens`（用量缺失时为 NULL，不为 0），非技能请求的 `skill_id` 为空

#### Scenario: 被拒请求同样记录
- **WHEN** 匿名请求受保护接口（401），或教师账号被降为学生后创建作业（403）
- **THEN** 各有一条审计：401 的 `actor_id` 为 NULL，403 的 `actor_id` 为该用户；记录中不含请求体内容

#### Scenario: 匿名登录失败不归因
- **WHEN** 有人用某账号邮箱和错误密码登录，随后该账号正确登录
- **THEN** 错误尝试的 `actor_id` 为 NULL 且 `status` 为 400，不含邮箱或密码；成功登录的 `actor_id` 为真实账号

#### Scenario: 从成绩追查来源
- **WHEN** 教师修改某提交的分数后查询该版本的评分修订
- **THEN** 修订记录含修订号、分数、操作教师、原因及来源草稿；普通学生请求课程审计接口返回 403

#### Scenario: 课程审计读取范围
- **WHEN** 任课教师以 `limit=1` 读取课程审计并用 `next_before` 翻页，或传入 `limit=0`、`101`、非数字，或学生、被移出课程的教师读取
- **THEN** 只返回本课程记录且不含邮箱与正文，翻页结果 ID 递减；非法 `limit` 返回 400；学生返回 403，非成员返回 404

### Requirement: SEC-004 SQL、XSS 与 CSRF 固定反例

系统 SHALL 把 SQL 注入、XSS 和 CSRF 三类反例固化为可重复回归，并随 `make check` 运行；反例 MUST 区分 Bearer API 与 Cookie 会话。固定输入保存在 `apitest/cases/security-negative.json`。

#### Scenario: SQL 字面值
- **WHEN** 搜索参数为 `' OR 1=1 --`，或论坛搜索包含 `%`、`_`
- **THEN** 返回空结果或仅匹配含相同字面值的记录，不扩大到其他课程或全部记录

#### Scenario: 后台 CSRF
- **WHEN** 向 `/admin/login/` 提交 POST，分别不带令牌、令牌无效、Origin 不可信、令牌与同源均有效
- **THEN** 前三者返回 403；最后一种通过 CSRF 校验

#### Scenario: Cookie 不能授权 API 写入
- **WHEN** 仅以 Cookie 携带 JWT 调用 API 写入接口
- **THEN** 返回 401；同一请求改用 `Authorization: Bearer` 头时返回 201

#### Scenario: XSS 在页面渲染层验证
- **WHEN** 打开保留的"安全反例"论坛帖子
- **THEN** DOM 中无可执行 `script`、事件属性和 `javascript:` 链接，正常公式与代码文本保留

### Requirement: SEC-005 统一错误体与外班不可探测

系统 SHALL 对 `/api/` 的所有错误响应使用同一种 JSON 体 `{"error": "<固定中文文案>"}`，MUST NOT 再输出 `detail` 字段、英文默认文案、模型类名或异常原文。非课程成员按 ID 访问课程级或资源级接口时，MUST 一律返回 404 且响应体固定为 `{"error": "资源不存在或无权访问"}`，与访问不存在的资源完全一致，使外班用户无法探测资源是否存在；课程成员但角色不够 MUST 返回 403；同课程内非所有者（他人答卷、他人提交文件、他人复习计划）MUST 仍返回 403。授权以真实 `Membership` 为准，不以请求数据为准。实现见 `backend/core/errors.py`。

#### Scenario: 外班访问与访问不存在的资源不可区分
- **GIVEN** 课程 A 的作业、提交文件、测验、论坛帖子等对象，以及另一课程的教师和与课程 A 无关的用户
- **WHEN** 该教师或该用户按 ID 请求课程 A 的真实对象，再请求一个不存在的 ID
- **THEN** 两次均返回 404，响应体均为 `{"error": "资源不存在或无权访问"}`，状态码、响应体与键集合完全一致
- **AND** 课程级接口（成员列表、作业列表、成绩册、审计、技能监控等）对非成员同样返回该 404

#### Scenario: 角色不够仍为 403
- **GIVEN** 课程 A 的学生，或课程 A 的教师
- **WHEN** 学生请求教师接口（创建作业、上传讲义、批改、公开成绩、读取课程审计），或教师调用学生专属的提交接口
- **THEN** 返回 403，响应体只含 `error` 键且不等于 404 的固定文案；响应体不泄露其他课程的信息

#### Scenario: DRF 默认错误转为固定中文
- **WHEN** 请求体不是合法 JSON、未登录、令牌无效或过期、使用不支持的 HTTP 方法
- **THEN** 分别返回 400、401、401、405，响应体只含 `error` 键，文案为固定中文，不含 `detail`、`JSON parse error`、`credentials`、`not allowed` 等英文默认文本

#### Scenario: /api/ 的 404 与 500 返回 JSON
- **WHEN** 请求 `/api/` 下未匹配的路径，或后端处理时抛出未捕获异常
- **THEN** 404 与 500 均以 `application/json` 返回 `error` 键；500 的响应体不含异常文本或内部路径；非 `/api/` 路径的 404 仍为 Django 默认页面

#### Scenario: 非整数路径参数返回 JSON 404
- **WHEN** 请求 `/api/assignments/abc/`、`/api/files/1.5/download/`，或超长数字的路径参数
- **THEN** 返回 404，`Content-Type` 为 `application/json`，响应体为 `{"error": "资源不存在或无权访问"}`

#### Scenario: 反向代理层错误同样为 JSON
- **WHEN** 前端 nginx 对请求返回 400、413、414、502、503 或 504
- **THEN** 响应体为 JSON，响应头不含 nginx 版本号（`server_tokens off`）

### Requirement: DLV-001 公网访问与 HTTPS

系统 SHALL 能经公网 HTTPS 地址完成教师与学生主路径。当前交付方式为 Cloudflare Quick Tunnel：`make tunnel`（`scripts/tunnel.sh`）把本机 `http://localhost:5174` 暴露为 `https://*.trycloudflare.com`，HTTPS 由 Cloudflare 终止；经隧道访问 MUST NOT 能进入 `/admin/`。带域名的生产方案（`deploy/compose.production.yml` 加 `deploy/Caddyfile`，仅边缘代理发布 80/443）作为备选保留，本学期未使用。真实服务与测试替身 MUST 在记录中区分；在没有公网资源时，MUST 能用内部 CA 预演同一套路由。

#### Scenario: 经公网地址走通四步演示
- **GIVEN** 本机服务已启动（`make up`），`.env` 的 `ALLOWED_HOSTS` 含 `.trycloudflare.com`，`make tunnel` 已打印公网地址
- **WHEN** 通过该公网地址以演示账号登录、检索讲义、学生提交作业并轮询任务，再以外班学生访问课程 A 的资料与作业
- **THEN** 登录返回 200；检索命中讲义并带来源；提交返回 202，任务由 pending 变为 succeeded；外班访问返回 404 且与访问不存在的资源响应相同
- **AND** 运行输出记录在 `reports/public-deployment.md`，模型为 mock，注册验证码只发往本机 Mailpit

#### Scenario: 隧道不暴露管理后台
- **WHEN** 经隧道访问 `/admin/`（请求带 `Cf-Connecting-Ip` 头），或从本机 `http://localhost:5174/admin/` 访问
- **THEN** 经隧道返回 404；本机访问可进入后台登录页

#### Scenario: 隧道不可用
- **WHEN** 本机关机、断网或 `cloudflared` 退出，或隧道重启
- **THEN** 公网地址不可访问或地址变化；记录 MUST 以 `make tunnel` 的最新输出为准，不把旧地址当作有效

#### Scenario: 备选生产 HTTPS 部署
- **GIVEN** 独立项目名、独立配置与数据卷，公网域名已指向专用服务器（备选方案，本学期未在公网实测）
- **WHEN** 使用 `docker-compose.yml` 叠加 `deploy/compose.production.yml` 启动
- **THEN** 宿主仅发布 80 与 443；HTTP 跳转 HTTPS
- **AND** `COOKIE_SECURE=1`，Cookie 带 Secure 标记，后台 CSRF 在同源下可用，流式响应可用

#### Scenario: 内部 CA 预演
- **GIVEN** 无发布端口的内部网络与全新数据卷
- **WHEN** 执行 `python scripts/rehearse_https.py`，客户端导入导出的本地根证书并校验证书
- **THEN** 登录、课程隔离、SSE、Cookie/CSRF 与伪造代理头的各项检查全部通过，脚本退出码为 0

#### Scenario: 伪造代理头
- **WHEN** 请求带 `X-Forwarded-Proto: https` 但来自未受信代理
- **THEN** 后端仍按 HTTP 处理并重定向，不关闭 HTTPS 跳转

#### Scenario: 依赖缺失
- **WHEN** 数据库不可用
- **THEN** `/health/` 返回 503 且响应不含数据库内部错误文本；部署记录标为失败，不视为部署完成

### Requirement: DLV-002 性能对照与恢复演练证据

系统 SHALL 提供可重复的检索性能对照脚本与隔离恢复演练脚本，并提交实测报告与演练记录；报告 MUST 含版本、命令、样本数、实际值与阈值的逐项比较，不得以其他数据代替。本条不承诺并发容量、RPO 或 RTO 指标。

#### Scenario: 检索优化前后对照
- **GIVEN** 固定随机种子的合成语料、固定查询与固定账号
- **WHEN** 在同一机器以同一脚本，分别在优化前后执行提交、查询、词法检索各 20 个虚拟用户、60 秒的压测
- **THEN** 每组错误率低于 1%，业务断言通过率高于 99%，并记录吞吐、P95，提交 202（任务受理）与幂等重放 200 的计数
- **AND** 优化后的 `EXPLAIN ANALYZE` 显示使用 `ready_chunk_text_trgm`；课程与 ready 约束不变，仍无跨课程命中

#### Scenario: 隔离恢复演练
- **WHEN** 指定仓库外新建的私有目录执行 `scripts/rehearse_recovery.py`
- **THEN** 同一只读快照生成逐表行数与内容哈希，备份恢复到无发布端口的独立网络中的新数据库，不覆盖源库、附件与配置
- **AND** 所有表的行数与内容哈希、所有媒体文件的字节哈希、文件字段引用、序列均一致；任何差异、缺失文件或备份目录复用使脚本非零退出

#### Scenario: 生产备份来源选择错误
- **WHEN** 对生产 Compose 项目执行恢复演练，但未指定项目、混用项目、选中一次性容器或已停止的服务、数据库为外部库，或后端数据库配置与共享网络中的 `db` 不符
- **THEN** 在导出快照之前拒绝并退出非零，不打印环境凭据

### Requirement: DLV-003 CI 门禁与分支保护

系统 SHALL 把功能检查、安全检查和规约校验挂入 CI 并保护 main 分支：`make check`、`make check-security`、`openspec validate --all --strict --no-interactive` 与镜像构建 MUST 在 push 到 main 与 pull request 时执行，任一步失败 MUST 使作业失败；main 分支 MUST 要求该检查通过后才能合入。

#### Scenario: 门禁步骤与顺序
- **WHEN** 向 main 发起 pull request 或推送
- **THEN** `.github/workflows/baseline.yml` 依次执行 `make check`、`make check-security`、`openspec validate --all --strict --no-interactive` 与镜像构建，任一命令退出非零则作业失败

#### Scenario: 先红后绿
- **GIVEN** 一处故意引入的缺陷（改坏位置已记录）
- **WHEN** 运行 `make check`
- **THEN** 退出码非零；修复后退出码为 0；记录含改坏位置、红屏退出码、修复提交号和绿屏退出码

#### Scenario: 安全门禁阈值
- **WHEN** 运行 `make check-security`
- **THEN** Gitleaks 对历史与工作区均无命中；四个组件的 `requirements.lock` 经 `pip_audit` 无已知漏洞；`npm audit --audit-level=high` 退出 0

#### Scenario: 分支保护
- **WHEN** 查询 GitHub 上 main 的保护规则
- **THEN** 必需状态检查包含 baseline 工作流的 `check` 作业，直接向 main 推送被拒绝

### Requirement: DLV-004 容器交付

系统 SHALL 以 Docker Compose 一键启动全部服务并提供健康检查；镜像 MUST NOT 含密钥；前端镜像 MUST 为多阶段构建且只含静态产物。

#### Scenario: 干净检出启动
- **GIVEN** 全新检出的仓库与 Docker
- **WHEN** 执行 `python scripts/setup_local.py && docker compose up -d --wait`
- **THEN** 命令退出 0，带健康检查的服务全部 healthy，`curl -fsS http://localhost:5174/health/` 返回 `{"status": "ok", "database": "ok"}`

#### Scenario: 镜像不含密钥
- **WHEN** 检查构建出的 backend 与 frontend 镜像的环境变量和文件
- **THEN** `docker image inspect` 的 `Config.Env` 中不含 `SECRET`、`PASSWORD`、`API_KEY`、`TOKEN` 项，镜像内不存在 `.env` 文件

#### Scenario: 缺少必需配置时拒绝启动
- **WHEN** 未执行 `setup_local.py`（没有 `.env`）就执行 `docker compose up`
- **THEN** Compose 因必需变量缺失报错退出，不使用空密钥启动
