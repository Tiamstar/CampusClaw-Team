# 学生A 使用记录（AI 模拟使用者，不是真人）

- 角色：课程 A 学生（账号为 creds.json 的 student_a，无建课权限）；本记录由 AI 通过 curl 按 docs/api.md、docs/demo.md 操作得出，不计入真实用户反馈人数。
- 日期：2026-12-08（UTC 14:03–14:05），环境 `http://localhost:5174`，mock 模型（演示模式）。
- 令牌、密码未写入本记录。课程 A=3（讲义 2、作业 2），课程 B=4（讲义 3、作业 3）。
- 字段说明：每条含 会话标识(X-Request-ID)、接口、观察到的返回、期望、差异、处理建议。成功步骤只记一行。

## 一、走通的步骤（成功）

| # | 会话标识 | 接口 | 观察 |
| --- | --- | --- | --- |
| 1 | 407ebc51563a438a82b50bb0915769f8 | POST /api/auth/login/ | 200，含 access/refresh |
| 2 | acf98f892d21446ba78a47d438dc2cf2 | GET /api/me/ | 200，role 信息正常，can_create_course=false |
| 3 | 1569d71efbfe4dc99eba5751279dee20 | GET /api/courses/ | 200，仅返回课程 A（role=student），不含课程 B |
| 4 | c1ddb6da0e194e5a95dd35af80c963d6 | GET /api/courses/3/overview/ | 200，待交 1、missed 1 |
| 5 | 24b63c1a7ca349c2b3ee929434b9f2ae | GET /api/courses/3/materials/ | 200，2 份讲义 |
| 6 | 89d6693764544b8ca92b5b94504ffb6c | POST /api/assignments/2/submit/（Idempotency-Key + 文字 + result.txt） | **202**，`task_id=2`，`submission_task.status=pending` |
| 7 | 见下文 | GET /api/submission-tasks/2/ | 见第三节 |
| 8 | 64c0e408942642f69000160a6800af0c | 同键同内容重放 | 200，返回原回执（task_id 仍为 2，没有新建版本） |
| 9 | 409 那条 9ec336a390374053aafe72ce54bae27b | 同键改内容 | 409「相同提交标识对应的内容已变化，请重新提交」，清楚 |
| 10 | 04b6491e29e84c80844169ccfb4a2cd3 | POST /api/agent/threads/4/messages/stream/ | 200，SSE，摸到正确字段 `content` 后成功 |
| 11 | — | 越权 7 项 | 全部被拒（见第五节） |

## 二、讲义与知识库

### 2.1 查看、下载讲义 —— 成功
- GET /api/files/2/download/ → 200，拿到 markdown 原文（`量子退火实验课讲义`）；GET /api/files/2/preview/ → 200（HTML 预览）。无问题。

### 2.2 讲义列表里的“索引失败”提示
- 会话标识：24b63c1a7ca349c2b3ee929434b9f2ae；GET /api/courses/3/materials/
- 观察：**两份讲义（包括正常的 a.md）都是** `index_status:"failed"`、`index_error:"知识索引未完成，请联系任课教师"`。
- 期望：学生打开讲义列表看到的都是可用的资料。
- 差异：讲义能下载，却显示“索引失败”；学生看到“请联系任课教师”，但学生没法判断是自己的问题还是老师要处理的问题，也不知道失败后果是“搜不到”。
- 建议：改进。给学生的文案改成“这份讲义可以下载，但暂时不能被搜索/问答引用”。

### 2.3 教师留下的 ppt 讲义（id=4，legacy.ppt）
- 作为学生看到：列表里排第一（最新创建），标题 `legacy-ppt`，`preview_supported:false`，`preview_note:"PPT 暂不支持在线预览，请下载后查看"`，同样 `index_status:"failed"`。
- 这条提示是清楚的（知道可以下载，不能在线看）。但同一条还带“知识索引未完成，请联系任课教师”，我会困惑：是不是我要找老师。
- GET /api/materials/4/preview/ 与 /materials/2/preview/ 都返回 404「资料尚未建立可预览文本索引」(会话标识 69b0ab45…、f4db9808…)。
- 期望：a.md 已经能通过 files/2/preview/ 预览，materials/2/preview/ 却 404，两个“预览”接口结果不一致；学生不知道该用哪个。建议：改进（前端只用 files/{id}/preview/ 的话，文档里应说明 materials/{id}/preview/ 的差别）。

### 2.4 知识库检索「量子退火」
| 模式 | 会话标识 | 接口 | 返回 | 评价 |
| --- | --- | --- | --- | --- |
| 默认（hybrid） | 5c1d8156fc594abca969336ef095c05a | GET /api/courses/3/knowledge/search/?q=量子退火 | **503** `{"error":"未配置嵌入模型服务"}` | 未命中也没伪造，但这是服务端配置问题，对学生是死路；“嵌入模型”一词学生看不懂；没说“请改用关键词”或联系谁 |
| `mode=keyword` | b2ea59307de541d28ee4b06ddee500d5 | 同上加 `&mode=keyword` | 200 `{"hits":[],"answer":"资料中未找到相关内容"}` | 没有伪造，但讲义标题明明就是“量子退火实验课讲义”，却“未找到”，因为索引失败。字面看像“资料里没有”，会误导学生以为讲义没提 |
- 另：我一开始用 `?keyword=` 参数，得到 400「检索内容不能为空」(1c347da1c6b2480cb72a519039a6480d)；正确参数是 `q`，需要查文档才知道。
- 命中、来源：两种模式都无命中，因此没有带来源，没有出现伪造的命中；不适用“来源”。
- 建议：改进。503 的文案对学生改为“检索服务暂不可用，请稍后或联系老师”；“资料中未找到相关内容”在索引失败时应区分为“资料尚未可检索”。

## 三、四步演示前三步：提交与轮询

- 请求：POST /api/assignments/2/submit/，multipart，字段 `text_content`（文字）+ `files`（88 字节 result.txt），请求头 `Idempotency-Key`。
- 返回 **202**，body 含 `task_id:2`、`submission_task.status:"pending"`、`accepted_at:2026-12-08T14:03:50.478932Z`，响应约 50 ms。
- 轮询 GET /api/submission-tasks/2/：我的第一次轮询发出时任务已经是 `succeeded`（本次共 6 次轮询均 succeeded）。`started_at` 14:03:50.947，`finished_at` 14:03:50.951，从受理到完成约 **0.47 秒**（服务端时间戳）。
- 观察到的状态变化：仅在 202 回执里看到 pending，轮询没采到 pending/running，直接 succeeded。这与 docs/demo.md「任务很快完成时可能采不到 running」一致，不算异常；但对想“看进度条”的学生来说，演示几乎看不到变化。建议：不是问题（已有文档说明）。
- 摸索困难：docs/demo.md 里命令只演示了 `text_content`，**附件字段名 `files` 文档里没有给出**，我是猜的（猜中，`file`、`attachment` 我没试）。建议：在 docs/features/coursework.md 或 api.md 写明 multipart 字段名。
- 提交后 GET /assignments/2/ → `submission_status:"submitted"`，`my_versions` 里有我的版本，一致。

## 四、幂等、不允许附件、已过期

| 场景 | 会话标识 | 返回 | 评价 |
| --- | --- | --- | --- |
| 同键重复提交（内容相同） | 64c0e408942642f69000160a6800af0c | 200，原回执，task_id=2 | 符合 coursework.md；与首次的 202 区分，清楚。注意：200 而不是 202，如果前端只认 202 会误判，建议文档在 demo.md 里写明“重放为 200” |
| 同键，内容改变 | 9ec336a390374053aafe72ce54bae27b | 409「相同提交标识对应的内容已变化，请重新提交」 | 清楚；但“提交标识”这个词对学生是陌生概念 |
| .exe 附件 | b46533623ebb47dfa25a6272c3c87c27 | 400「evil.exe：不支持此文件格式」 | 清楚地拒绝了并指明文件名；但没有说“支持哪些格式”，学生不知道改交什么 |
| .php 附件 | 648c8311d1064f8e959e8de888cc1053 | 400「x.php：不支持此文件格式」 | 同上 |
| 已过期作业 id=4 提交 | 9822c38158ab419783b5cb131a9d8f37 | **403** `{"detail":"作业已截止"}` | 文案清楚；但**错误键是 `detail`，不是 api.md 约定的 `error`**，前端按 `error` 取文案会取不到；另外截止应属于业务状态而非“权限”，403 可接受 |

补充：
- 作业 id=2 的 `allowed_extensions` 是空数组 `[]`，我无法从作业详情看出允许哪些扩展名，但 .exe 仍被拒（应当是系统全局白名单）。建议：详情接口把实际生效的白名单列出来。
- 过期作业 id=4 在作业列表里排在前面，标题「过期作业」，没有标注“已截止”状态字段，`submission_status:"unsubmitted"`；overview 里 `missed_assignments:1`，但 `assignments` 列表只列了作业 2。作为学生，我从 id=4 的 due_at（昨天）能看出已过期，但列表没有明确的“已截止”标签。建议：改进（加 `is_closed` 之类字段）。教师的测试残留对学生显得像一个“漏交的作业”，有些扎眼，但这是残留数据而非系统缺陷。

## 五、越权尝试（学生令牌）

| 操作 | 会话标识 | 返回 | 文案 | 清楚度 |
| --- | --- | --- | --- | --- |
| POST /courses/3/assignments/ 创建作业 | f10ddae0493c4cae9307e544c6b4c87e | 403 | 「仅教师可发布作业」 | 清楚 |
| POST /courses/3/materials/ 上传讲义 | 38a1ec5a6d454e05b966da480a38f808 | 403 | 「仅教师可上传资料」 | 清楚 |
| PUT /courses/3/assistant/ 修改助手配置 | b496380fbd134acebe08ec43c3d163d7 | 403 | 「仅任课教师可修改课程助手」 | 清楚 |
| GET /courses/3/audit-events/ 审计事件 | 79245aa7d2524eb1be3d52390a497246 | 403 | 「仅任课教师可查看审计」 | 清楚 |
| GET /courses/3/skill-monitor/ | 4a7474ab80284059a1750d49842df31a | 403 | 「仅任课教师可查看运维统计」 | 清楚 |
| GET /assignments/2/submissions/ | ce1465145b68476ea3cda351798298d4 | 403 | 「仅教师可查看提交」 | 清楚 |
| POST /courses/3/knowledge/reindex/ | 8947e56b1ba9481b82931c29cbeb6694 | 403 | 「仅教师可重建索引」 | 清楚 |
| 无令牌访问 audit-events | 无（未记） | 401 | `{"detail":"身份认证信息未提供。"}` | 清楚，键是 `detail` |

- GET /courses/3/assistant/（学生读取）→ 200，`can_edit:false`，`use_knowledge:false`，`revision:0`。**课程 A 助手没有开启知识库**，所以问助手关于讲义的问题也不会引用讲义（见第六节）。
- 全部越权被拒，无异常。

## 六、课程助手提问（摸索过程）

1. GET /agent/threads/ → 200 `[]`。
2. POST /agent/threads/ body `{}` → 201，创建了 id=3，`course_id:null`（未绑定课程）；我没有被提示需要 course_id。再 `{"course_id":3}` → 201，id=4，绑定课程 A。**两个线程都建好了，但 docs/api.md 没写 body 字段**（只写“指定课程时须为成员”）。
3. POST /agent/threads/4/messages/stream/，body 字段尝试：
   - `{}` → 400「消息不能为空」(b607c1af…)
   - `{"question":…}` → 400「消息不能为空」(7056354f…)
   - `{"message":…}` → 400「消息不能为空」(d98a29f9…)
   - `{"content":…}` → 200 SSE，成功 (04b6491e29e84c80844169ccfb4a2cd3)
   - **困难**：「消息不能为空」只说为空，不提字段名，我猜了 4 次才对；用户已传了 `question`/`message` 却被说“为空”，容易误导。建议：改进，文档写明字段 `content`，错误信息提示“请在 content 字段提供消息”。
4. SSE 返回：`message_start` → 7 个 `delta`（分片，每片 8 字左右）→ `message_end`，`citations:[]`。内容为「【演示模式，未调用真实模型】我已收到你的问题。…」，明确标注演示模式，没有伪造答案或来源，这点好。
5. 第二个问题「实验一要求我做什么？请引用讲义」(65b9d1ed…/5596ce7b4ea247f5ac525583689067db) 同样 `citations:[]`，没有说明为什么没有引用（`use_knowledge:false` + 讲义索引失败）。学生看不到“助手没读讲义”的原因。建议：改进，在回答里提示“助手未启用资料检索”。
6. GET /agent/threads/4/messages/ → 200，历史完整，两个线程里留下了我的测试消息。无问题。

## 七、跨班访问（四步演示第四步）

| 接口 | 会话标识 | 返回 | 是否泄露“资源存在” |
| --- | --- | --- | --- |
| GET /files/3/download/（课程 B 讲义文件） | 77a7b5794b5d4bffa77e0a0fa5aadad8 | **404** `{"detail":"未找到。"}` | **有差异**：不存在的 id（99999）返回 404 `{"detail":"No StoredFile matches the given query."}` (bddb6866…)，正文不同，可以区分“存在但无权”和“根本没有”；且英文文案泄露内部模型名 `StoredFile` |
| GET /files/3/preview/ | 2b0d560351e84fe59b9e80b9c94a1aff | 404 `未找到。` | 同上 |
| GET /materials/3/preview/ | a06895854d1549b0b639a18530147f29 | 404 `资料不存在` | 无：与不存在 id（99999，e01bc5aba9874dc9aaff6d606bff6eeb）完全一致 |
| GET /courses/4/materials/ | 008032457b984525809fd6924a4ea6da | **403** `无权访问课程` | 无：不存在课程 99999 也返回同样的 403 `无权访问课程`（2e7dcaf8…） |
| GET /courses/4/assignments/ | def77be5e6bf4b52a737db3c2183617c | 403 `无权访问课程` | 无，同上 |
| GET /assignments/3/（课程 B 作业） | c9b000b1537944bb8b0bccf8af7fb3a1 | **403** `无权访问作业` | **泄露**：不存在的作业 id（99999）返回 404 `{"detail":"No Assignment matches the given query."}` (068c5348…)；403 vs 404 即可探测作业 id 是否存在，且英文文案泄露模型名 `Assignment` |
| GET /courses/4/ 课程信息 | d13e959a92944f54a60dd8d4d77323d7 | 403 `无权访问课程` | 无：与不存在课程 99999 同一返回（85946c02…） |
| GET /courses/4/overview/ | 33ca36ea12fe4604a41ac692ee236d40 | 403 | 无 |
| GET /courses/4/members/ | 049bb6133b28496fb60816de6ea38581 | 403 `无权查看成员` | 未单独对比，应同类 |
| POST /assignments/3/submit/ | ede335d9439a43329505606613cc0541 | 403 `仅本课程学生可提交` | 作业 99999 我没试，未对比 |
| GET /courses/4/assistant/ | 3aac848c6a434b2582b50ecd53e2d65c | 404 `课程不存在` | 与 knowledge/search 的 404 `无权访问课程`（271c0a2c…）、audit-events 的 404 `课程不存在` 不一致 |

结论：
- 全部被拒（没有任何一个返回 200），演示第四步 **“课程 B 学生/A 学生访问对方讲义文件得 404”成立**（files/3/download 为 404）。
- 但**状态码与文案混用**：同样是“非成员”，课程类接口 403、assistant/search/audit 类 404，作业详情 403，文件 404；这点 api.md 已声明“两类并存”，属已知限制，但对用户理解不友好。
- **存在性泄露 2 处**：`/files/{id}/download/`、`/files/{id}/preview/`（存在=“未找到。”，不存在=“No StoredFile matches the given query.”）；`/assignments/{id}/`（存在=403，不存在=404）。课程接口和 materials/{id}/preview 没有泄露。
- 英文 DRF 默认文案外露（`No StoredFile matches…`、`No Assignment matches…`）也是用户可读性问题（项目其余文案都是中文）。
- 建议：改进。让两种情形返回完全相同的状态码与正文（统一 404 + 中文“资源不存在”）。

## 八、整体感受（不超过 150 字）

登录、看课程、提交作业、幂等重放都很顺：202 回执明确，重放与改内容各有清楚提示，越权文案也清楚。卡的地方：提交附件字段名、助手消息字段名（`content`）文档没写，只能猜，且“消息不能为空”误导。讲义列表全显示“索引失败”，检索 hybrid 报 503“未配置嵌入模型服务”，keyword 查不到，学生不知道是没有这内容还是系统问题；助手也不引用讲义。跨班虽被拒，但作业与文件接口能通过差异探测对方资源是否存在，并露出英文默认报错。
