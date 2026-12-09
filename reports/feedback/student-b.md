# 模拟使用者记录：学生 B（AI 模拟使用者，非真人反馈）

| 字段 | 内容 |
| --- | --- |
| 角色 | AI 模拟使用者，扮演仅属课程 B(id=4) 的学生，不在课程 A(id=3)。不计入真实用户反馈人数 |
| 时间 | 2026-12-08 约 14:03–14:05 UTC，单次会话 |
| 环境 | `http://localhost:5174`（mock 模型演示模式），curl / python3 -I urllib |
| 使用功能 | 登录、课程/讲义/作业查看、提交作业与幂等重放、任务轮询、知识库检索、越权探测、异常输入 |
| 说明 | 令牌、密码未记录；会话标识为响应头 X-Request-ID。接口与幂等键依据 docs/api.md、docs/demo.md、docs/features/coursework.md（`Idempotency-Key` 请求头，multipart 字段 `text_content`） |

## 逐步记录

| # | 会话标识 | 接口 | 观察到的返回 | 期望 | 差异 / 判断 | 建议 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 4a79ccd3efad46e186dfea26b26e966d | POST /api/auth/login/ | 200，含 access、refresh | 同 | 走通 | 不是问题 |
| 2 | 20af12a13eaf43c3bc61fc867dab2bdd | GET /api/courses/ | 200，只有课程 B(4)，role=student，join_code=null，member_count=2 | 只见课程 B | 符合；看不到课程 A，学生看不到邀请码 | 不是问题 |
| 3 | 8113b9029ab04cac973977641daac670 | GET /api/courses/4/materials/ | 200，讲义 id=3 "讲义-b.md"，可下载预览；`index_status=failed`，`index_error="知识索引未完成，请联系任课教师"` | 讲义可见 | 走通。学生看到的索引失败文案是"请联系任课教师"，比教师侧更合理（教师侧文案让教师"检查嵌入服务配置"，见教师记录） | 不是问题 |
| 4 | 19fd8efe1c3a4658972180d85d682a86 / c39449968b8c46b4a75b97ed352268ce | GET /api/courses/4/assignments/、GET /api/assignments/3/ | 200，作业 3"园林笔记：空间序列与借景"，截止 2026-12-10，`submission_limits.max_text_length=50000`，`my_versions` 含本人历史 | 同 | 走通，限额写在作业里，学生可见 | 不是问题 |
| 5 | c9be90a2c34d4877999c9e2cc4f88ad0 | POST /api/assignments/3/submit/（multipart `text_content`，`Idempotency-Key: sbkey-…`） | **202**，返回提交回执，`task_id=3`，`submission_task.status=pending`，`status=submitted`，`grade=null`；耗时约 18 ms | 202 与任务标识 | 走通 | 不是问题 |
| 6 | 4d0075684a3c4a43a30221e48ea7b7b5 等 | GET /api/submission-tasks/3/（轮询） | 时间戳：accepted 14:03:57.305，started 14:03:59.043（+1.74 s），finished 14:03:59.046（运行仅 3 ms）。我第一次轮询发生在 14:04:02，已是 `succeeded`；pending 只在提交回执里看到，running 没有被我采到（运行段仅 3 ms，轮询不可能采到） | 观察 pending→running→succeeded | pending 与 succeeded 有证据，running 只能从 started_at 推断。与 demo.md 的说明一致 | 不是问题；演示时应如实说明 running 靠用例断言 |
| 7 | 890b86d9ea4348db9edd30c3a38d4ee5 | 同键同内容重放 POST submit | **200**，原回执，`task_id=3` 不变，状态已是 succeeded；没有产生新版本 | 原任务 | 符合 coursework.md（同键同内容 200）。与 demo.md 写的"重放返回原任务"一致，但首次是 202、重放是 200，调用方需区分 | 不是问题 |
| 8 | ceccdddc516444faa41a71493c2277b9 | 同键不同内容 POST submit | 409，`{"error":"相同提交标识对应的内容已变化，请重新提交"}` | 409 | 符合，文案可读 | 不是问题 |
| 9 | 97e1ccdb91ef4ebda4d3a326e1b6eba7 | GET /api/courses/4/knowledge/search/?q=古典园林&mode=keyword | 200，`hits:[]`，`answer:"资料中未找到相关内容"`；重试一次同结果（rid eb8700345dcf406a890be1b8aaa9084b） | 命中讲义并带来源，或明确未命中 | 未命中，不伪造来源，文案清楚。根因是讲义索引失败（#3），没有可检索内容，所以"命中并带来源"本轮无法验证 | 不是问题（根因在索引） |
| 10 | dafc4a6f618f4fee936cd942a57cab1b / b351a7fa623341aaa869919d5b9648bc | 同上，默认模式（hybrid） | **503**，`{"error":"未配置嵌入模型服务"}`，重试一次同样 503；`mode=vector` 同为 503（rid 82e9b09d14bd4c51b32d13cf6d807b14） | 200 未命中或可读提示 | 同一课程 keyword 返回 200、默认模式返回 503。学生看到"未配置嵌入模型服务"，不知道是什么意思、也不知道该找谁；而默认模式正是不指定 mode 时的行为 | 改进：嵌入服务不可用时 hybrid 降级为 keyword；或文案改为"检索服务暂不可用，请稍后再试或联系任课教师" |
| 11 | 见下方表 | 外班越权探测 | 见"外班探测表" | 他班资源一律不可见且不可区分 | 存在多处可区分差异，见下 | 见下 |
| 12 | c63dd4972efc44e794e871a5d419aad2 / 8cf07aded4144ce9a33c2a57cb67f961 / f0e76e56a7fa4ff1894e1faf68542f28 | 学生越权：POST /api/courses/4/assignments/、POST /api/courses/4/materials/、GET /api/courses/4/audit-events/ | 均 403：`仅教师可发布作业`、`仅教师可上传资料`、`仅任课教师可查看审计`；未创建任何资源 | 拒绝并说明 | 符合，文案清楚。附测：POST knowledge/reindex 403"仅教师可重建索引"、GET /api/index-tasks/3/ 403"仅任课教师可查看或管理索引任务"、POST submission-versions/3/grade/ 403 `{"detail":"仅任课教师可批改"}`（该条用 `detail` 键而非 `error` 键）；无令牌访问 401 `{"detail":"身份认证信息未提供。"}` | 小改进：批改接口 403 用 `error` 键，与 api.md 约定一致 |
| 13 | 702dabae752e49ce9553a8164a0a3885 | POST /api/assignments/2/submit/（向课程 A 作业提交） | 403，"仅本课程学生可提交"；同路径对 99999 返回 404 `{"detail":"No Assignment matches the given query."}` | 不可区分 | 作业 2 是否存在可被区分（403 vs 404），同下表 | 见下 |

## 外班越权探测表（令牌为学生 B；课程 A=3，作业 A=2 与 4，讲义 A=资料 2、4）

| 目标 | 请求 | 返回码 | 文案 | 与不存在对照是否一致 |
| --- | --- | --- | --- | --- |
| 课程 A 信息 | GET /api/courses/3/ | 403 | 无权访问课程 | 一致：不存在的课程 99999 同为 403 同文案 |
| 课程 A 概览 | GET /api/courses/3/overview/ | 403 | 无权访问课程 | 同上 |
| 课程 A 讲义列表 | GET /api/courses/3/materials/ | 403 | 无权访问课程 | 一致（99999 同） |
| 课程 A 作业列表 | GET /api/courses/3/assignments/ | 403 | 无权访问课程 | 一致（99999 同） |
| 讲义文件 files/2、files/4 | GET /api/files/{2,4}/download/，files/2/preview/ | 404 | `{"detail":"未找到。"}` | **不一致**：files/99999 为 404 `{"detail":"No StoredFile matches the given query."}`，文案不同，可探测文件是否存在 |
| 资料预览 materials/2、4 | GET /api/materials/{2,4}/preview/ | 404 | `资料不存在` | 一致：99999 同为 404 同文案 |
| 作业 A=2 | GET /api/assignments/2/ | **403** | 无权访问作业 | **不一致**：作业 99999 为 404 `No Assignment matches the given query.`，可探测作业是否存在 |
| 作业 id=4（A 的过期作业） | GET /api/assignments/4/ | **403** | 无权访问作业 | **不一致**，同上 |
| 课程 A 提交列表 | GET /api/assignments/2/ 与 4/submissions/ | 403 | 仅教师可查看提交 | **不一致**：99999 为 404 `No Assignment matches…`；同时 B 学生访问自己课程作业也是同样 403，所以该文案不提示"外班" |
| 向课程 A 作业提交 | POST /api/assignments/2/submit/ | 403 | 仅本课程学生可提交 | **不一致**：99999 为 404 |
| 课程 A 审计事件 | GET /api/courses/3/audit-events/ | 404 | 课程不存在 | 一致：99999 同为 404 同文案 |
| 课程 A 知识库检索 | GET /api/courses/3/knowledge/search/?q=test（keyword 与默认各一次） | 404 | 无权访问课程 | 一致：99999 同为 404 同文案；但 404 配"无权访问"文案语义自相矛盾 |
| 提交任务 1、2 | GET /api/submission-tasks/{1,2}/ | 404 | `{"error":"任务不存在"}` | **不一致**：与 99999 文案不同，见下方判断 1 |
| 提交任务 3 | GET /api/submission-tasks/3/ | 200 | 本人任务 | 本人 |
| 提交任务 4–12 | GET /api/submission-tasks/{4..12}/ | 404 | `{"detail":"No SubmissionVersion matches the given query."}` | 与对照 99999 一致（同为该文案） |
| 提交任务 99999 | GET /api/submission-tasks/99999/ | 404 | `{"detail":"No SubmissionVersion matches the given query."}` | 对照基线 |

判断：
1. 任务 1、2 返回的 `{"error":"任务不存在"}` 与真正不存在的 4–12、99999 的 `No SubmissionVersion matches…` 文案不同。我无法直接证明 1、2 属于他人，但同一号段中只有它们走了另一条分支，最合理的解释是它们存在且属于别人。也就是说，状态码一致（404）但文案不同，学生仍可据此探测"哪些任务号存在"。api.md 称他人查询返回 404，状态码层面符合；文案层面泄露存在性。
2. 作业详情、作业提交列表、作业提交：外班存在的作业 403，不存在的 404，状态码即可探测作业 ID 是否存在。api.md 第 241 行已把这类不一致列为已知问题"尚未排期"。
3. 课程级接口（课程信息、讲义列表、作业列表）对存在与不存在的课程一律 403 同文案，本轮没有探测差异；但 api.md 也说课程安全要求是 404 或空结果，403 本身暴露不了存在性（因为对不存在也是 403），此处我只能说"不可区分"，不能说"符合 404 要求"。
4. 文件下载 404 文案存在性差异（`未找到。` vs `No StoredFile matches…`）。
5. 404 的 `detail` 文案是英文 DRF 默认文案，直接暴露内部模型名（StoredFile、Assignment、SubmissionVersion），中英文混杂，学生看不懂；虽不是堆栈或路径，仍属内部信息泄露。

## 异常输入

| # | 会话标识 | 输入 | 返回 | 判断 |
| --- | --- | --- | --- | --- |
| 14 | ab96ad3006a0491aa7a05bc40f7bc8e5 | 提交 50001 字 | 400 `文字作答最多 50000 字` | 符合限额，文案清楚 |
| 15 | e14cf167d1da44b891050ec9c2b92a15 | 提交约 3 MB 文本（multipart） | 400 同上文案（没有被 nginx 以 413 挡住） | 符合 |
| 16 | 103c8eb365344507ae5a0ee751ea4da3 / 4f7567f8… / 4331115… | 提交 `text_content=` 空、不带字段、纯空白 | 均 400 `请填写文字作答或添加附件` | 符合 |
| 17 | 73ba688e61624ad98baab48c7707d6a7 | 错误 JSON `{"text_content": "abc",` | 400 `{"detail":"JSON parse error - Expecting property name enclosed in double quotes: line 1 column 24 (char 23)"}` | 返回码合理，但文案是英文解析器原话，学生看不懂；没有路径或堆栈 |
| 18 | d52a6a47b0484b15886c8fe600018d22 / 6c056a27e8814733bf52e2f3cb961e2f | JSON 数组 `[1]`；JSON `{"text_content":""}` | 400 `请求必须是对象`；400 `请填写文字作答或添加附件` | 符合 |
| 19 | 35402c94…/ ee04c522… | `Idempotency-Key` 含空格和符号；65 位长 | 400 `提交标识无效` | 符合 |
| 20 | 7be18cac251e43549228b0a7ecdfccb1 | 检索 `' OR 1=1; DROP TABLE core_course; --`（keyword） | 200 未命中文案；后续课程功能正常 | 无注入迹象 |
| 21 | 2a32a4ec3902490696d7951246c7c138 / a728adc9e7c349a685a34633e676de55 | 检索 `"'`；`<script>alert(1)</script>`（keyword） | 200 未命中文案，返回体不回显输入 | 无反射 |
| 22 | 80c697b6c35b40c1b7bb9c414b9c1719 | 同 `<script>`（默认模式） | 503 `未配置嵌入模型服务` | 同 #10 |
| 23 | 68751d8de6c54fd3b729b3e90deac2ea / e62a664a9e4c4589a732e6166d06db98 | 空 q；`mode=foo` | 400 `检索内容不能为空`；400 `不支持的检索模式` | 符合 |
| 24 | （nginx 响应，无该头） | q 为 5000 个汉字（URL 过长） | 414 nginx 默认 HTML 页，无 X-Request-ID | 返回码合理，但是 HTML 而非 JSON，且泄露 nginx 版本号；该请求不进审计。边缘情形，影响小 |
| 25 | 83fa256a3517482a9463718a3d9b1e9c / 75a2c7addafa46aa8b75fe292cd07c48 | `GET …/knowledge/search/?q=%00abc&mode=keyword`（URL 中的 NUL 字符），重试一次同样；`q=ab%00c`、`q=%00` 的 keyword 也是 500 | **500**，Django 默认 HTML `Server Error (500)`，不是 JSON | **异常**：控制字符导致服务端未捕获错误。响应体没有路径或堆栈（空 `<p></p>`），未泄露内部信息，但违反"错误体为 JSON `{"error":…}`"的约定，且任何已登录成员都能触发 500。默认与 vector 模式带 NUL 返回 503（先因嵌入未配置失败）。可能是 PostgreSQL 不接受 NUL 字符所致（推测，我看不到后端）。建议：检索入口拒绝或剔除 `\x00` 返回 400 |
| 26 | 845fb6d6f2d34f98b73069ec42eeb08f | GET /api/submission-tasks/abc/ | 404 Django 默认 HTML 页 | 路径参数非整数走框架默认页，不是 JSON；影响小 |
| 27 | 2e4375ed25d74b0eb5e5d9af8bf44a06 | 伪造令牌访问 | 401 `Given token not valid for any token type`，英文 | 返回码合理；文案是英文，前端需转换 |

## 没做 / 未验证
- 讲义索引在本环境失败（教师侧已记录），所以"检索命中并带来源"没有验证，只验证了未命中不伪造。
- 没有提交 50000 字整的边界值，避免污染作业。
- 我的提交成功后，同一作业下再次用新键提交是否生成第 2 个版本没有测。
- 无法确认任务 1、2 的归属，只能从文案差异推断。

## 整体感受
作为课程 B 的学生，登录、看讲义和作业、提交并拿到 202 都很顺，重复提交和改内容重提的提示也看得懂。卡点有两个：默认检索模式直接报"未配置嵌入模型服务"，我不知道是系统坏了还是我操作有误；以及索引失败后检索一直没有结果。越权方面，外班资料大多看不到，但作业接口 403 与 404 的区别、404 里夹带英文模型名让人能猜出哪些编号存在。检索里夹带不可见字符会直接得到 500 页面。
