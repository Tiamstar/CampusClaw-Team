# 模拟使用者记录：教师（AI 模拟使用者，非真人反馈）

| 字段 | 内容 |
| --- | --- |
| 角色 | AI 模拟使用者，扮演任课教师（课程 A=3、B=4 的教师）。不计入真实用户反馈人数 |
| 时间 | 2026-12-08 约 13:59–14:02 UTC，单次会话 |
| 环境 | `http://localhost:5174`（本机部署，mock 模型演示模式），通过 curl / urllib 访问 |
| 使用功能 | 登录、课程列表、资料上传与索引、作业发布、课程助手、提交列表、审计事件 |
| 说明 | 令牌、密码未记录；会话标识为响应头 X-Request-ID |

## 逐步记录

| # | 会话标识 | 接口 | 观察到的返回 | 期望 | 差异 / 判断 | 建议 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | b68747d434144f10acb079e15b07a212 | POST /api/auth/login/ | 200，含 access、refresh | 同 | 走通 | 不是问题 |
| 2 | 2423b69efcf944d7b07e892af5a87b42 | GET /api/courses/ | 200，课程 B(4)、A(3) 均在，role=teacher，含 join_code、member_count | 同 | 走通。列表是 B 在前 A 在后，顺序无说明，不算问题 | 不是问题 |
| 3 | 785bde1b362f4bc3be7405c08756344d | POST /api/courses/3/materials/（a.md，title=讲义-a.md） | 202，资料 id=2，index_status=queued，任务 id=2 | 同 | 走通 | 不是问题 |
| 4 | 5b9f80c2939f4c40874d43086be06933 | POST /api/courses/4/materials/（b.md） | 202，资料 id=3，任务 id=3 | 同 | 走通 | 不是问题 |
| 5 | （轮询 GET /api/index-tasks/2/、3/） | 轮询索引任务 | 上传后约 1.5 秒进入 running（read_source、extract、embed），约 1.6 秒即 `failed`，error_code=`dependency_failed`，文案“索引未完成，请教师检查嵌入服务配置后重试”。我第一次轮询时已是终态，没采到 queued 或 running 的中间状态，状态是从任务 events 时间戳里读出来的 | 索引完成，状态 ready | **异常**：A、B 两份讲义均未能建立索引。我重试一次（POST /api/index-tasks/2/，`retry`，expected_revision=5，请求号 d87fed6454fa47e195046ef5140c7143，202，新任务 id=4；B 重试得任务 5）。重试同样约 1.7 秒后以 `dependency_failed` 失败。结果：两门课没有可检索资料。作为教师，我只能看到“检查嵌入服务配置”，但我自己无从检查或修复 | 改进：部署层需配置嵌入服务；教师侧文案可提示“请联系管理员”，而不是让教师去检查配置 |
| 6 | b913bc91c30e4c1099bd8e6c1b14a336 / 0be2eb9954e241b6972b456e972e6236 | POST /api/courses/3/materials/（bad.exe、bad.bin） | 400，`{"error":"不支持此文件格式"}` | 拒绝并说明 | 符合；但文案没有列出支持的格式 | 改进（小）：错误里附上支持的格式清单 |
| 7 | 07b4a2d0a68844f3a0d9b8b083f9580c | POST /api/courses/3/materials/（legacy.ppt，内容是文本，仅为测试） | 202，资料 id=4；任务 6 随后 failed，error_code=`unsupported`，文案“此格式可下载，但不支持文本索引；请上传 TXT、MD、CSV、PDF 或 DOCX” | 同 | 走通，文案清晰。附带说明：这份 legacy-ppt 是我的测试垃圾，没有删除资料的接口，已留在课程 A 的资料列表里 | 改进：教师需要删除资料的入口 |
| 8 | e2b9f3a7859a46bcadd5e9668e8b3398 | POST /api/courses/3/assignments/（标题“实验一：量子退火最大割”，due=+2 天 UTC） | 201，作业 id=2 | 同 | 走通 | 不是问题 |
| 9 | c0e2b60ff7d74656b4a049dd5f636d7a | POST /api/courses/4/assignments/（标题“园林笔记：空间序列与借景”） | 201，作业 id=3 | 同 | 走通 | 不是问题 |
| 10 | decd0a0712684fe4b647837e84f22f01 | POST /api/courses/3/assignments/（标题“过期作业”，due_at 为一天前） | **201，创建成功**（id=4，due_at=2026-12-07T14:00:43Z） | 400，截止时间不能在过去 | **异常**：过去的截止时间被接受。该作业已留在课程 A 的列表里，学生会看到一份已过期作业，也无法删除 | 改进：校验 due_at 须晚于当前；或至少前端二次确认。同时需要删除或关闭作业的入口 |
| 11 | 80c7fa3b6ea945299760a44639b1ba2c 等 | POST /api/courses/3/assignments/（缺 title / 空白 title / 无时区 / 缺 due_at） | 均 400，同一条文案“请填写有效标题和带时区的截止时间” | 400 | 状态码合理。四种不同错误共用一条文案，不能区分是标题问题还是时间问题 | 改进（小）：区分字段 |
| 12 | 45d153a362be414193d3b34604787b45 | POST 作业（max_score=-5） | 400，“分数须在 0–99999.99 之间，最多两位小数” | 400 | 符合，文案清楚 | 不是问题 |
| 13 | （数组请求体） | POST 作业（body 为 `[1]`） | 400，“请求必须是对象” | 400 | 符合 | 不是问题 |
| 14 | ddfb253b65874012a02de2731a511d4a | POST /api/agent/threads/（course_id=3） | 201，线程 id=2 | 同 | 走通。注意：文档里没写创建线程与流式提问的请求体字段，我是按猜测的 `{course_id,title}`、`{content,use_knowledge}` 才走通的 | 改进：api.md 补请求体字段 |
| 15 | fbe2742007924248be7742b63846200d | POST /api/agent/threads/2/messages/stream/（“量子退火实验课的第一次实验要求是什么？”，use_knowledge=true） | 200 SSE；回复为模板“【演示模式，未调用真实模型】我已收到你的问题…”，`message_end` 的 `citations` 为 `[]` | 命中讲义并带来源 | 未带来源，因为索引失败所以没有可命中内容（见 5）。没有伪造来源，这点符合预期。回复开头明示演示模式，这点诚实 | 不是问题（根因在 5） |
| 16 | 8b6d30e9d42a4ea68b0df67ed35b045d | 同上（“请问太阳系有几颗行星？”） | 200 SSE；与上一问**完全相同**的模板回复，citations=[] | 无命中时明确说“资料中未找到”，文档也写“无命中时直接返回固定的未命中回复” | **异常（与文档不符）**：命中类和未命中类问题得到同一段回复，看不出助手有没有检索过资料；没有“未找到相关资料”的说明。这是 mock 模式下的现象，我无法区分是模板化还是检索被跳过 | 改进：即使在演示模式，也应输出未命中提示，否则无法验收“未命中不伪造” |
| 17 | 4f899b5b4c8a412ea4c99d9f1f96aa8c | 同上（“量子退火”） | 同一模板，citations=[] | 同 15 | 同 15 | 同 15 |
| 18 | 9e8fbf132df24bcca57c104c0cbc822c | GET /api/courses/3/knowledge/search/?q=量子退火&mode=keyword | 200，`{"hits":[],"answer":"资料中未找到相关内容"}` | 索引失败时无命中 | 检索接口的未命中文案正常，不伪造 | 不是问题 |
| 19 | b7276d05be8849869d554f0c21dd3945 | GET /api/courses/3/knowledge/search/?q=太阳系（默认 hybrid） | **503**，`{"error":"未配置嵌入服务"}` | 200 未命中，或可读提示 | 与 18 对比：keyword 模式 200、默认 hybrid 模式 503，同一课程同一状况返回不一致。503 文案可读，但学生也会遇到 | 改进：嵌入服务不可用时 hybrid 降级为 keyword |
| 20 | 74bf1219091a4dc3be27faf18a682b40 | GET /api/courses/3/assistant/ | 200，`use_knowledge:false`，revision 0，skill_ids=[course-guide] | 新课程默认能带来源 | 助手默认**未开启**知识库。用户指南写“勾选‘参考课程资料’可让回答带来源”，但 api 里没有明确的逐条开关；我尝试 PUT 开启时被我所用工具的权限分类器拦截（该修改不在本次任务范围内），因此**没有验证开启后的行为**，这是未验证项，不是系统缺陷 | 改进：文档说明 use_knowledge 是课程级开关、默认 false |
| 21 | 4dcb805420ad4afb948608c6d309644c | GET /api/materials/2/preview/ | 404，“资料尚未建立可预览文本索引” | 索引未成功时无法预览 | 合理，文案清楚；原文件 files/2/preview/、download/ 均 200 | 不是问题 |
| 22 | de6a2584b164461aa00adabc78b87046 | GET /api/assignments/2/submissions/ | 200，列出学生 A，status=unsubmitted，versions=[] | 提交前为空 | 走通；教师能看到学生邮箱，符合文档 | 不是问题 |
| 23 | 18b077dbed7443ac8536ca5d448baac4 | GET /api/courses/3/audit-events/?limit=2&before=100（文档：observability.md 与 api.md，教师限定） | 200，`results[]` 含 actor_id、course_id、action、object_ref、status、request_id、skill_id、duration_ms，`next_before` 游标 | 同 | 走通。可以用 X-Request-ID 回查（如上面第 15 步请求号对应 `model.call` 事件）。注意：纯读请求（GET assistant、knowledge/search）也被写入审计，且 503 状态被记为 `status:"503"` | 不是问题 |

## 没做 / 未能验证

- 开启助手 use_knowledge 后命中讲义并带来源：未验证。我尝试开启时被权限拦截，且即使开启，索引失败，也不会有来源。
- 索引成功路径：全程未见到 `succeeded`，所以“轮询状态与用时”只有失败路径的数据：约 1.6 秒内 queued → running → failed，重试同样。

## 留在系统里的测试残留（学生可见，请知悉）

- 课程 A：资料 id=4（legacy-ppt，不可索引）、作业 id=4（“过期作业”，截止时间在昨天）。系统没有删除接口，我没法清理。
- 供学生使用的有效 ID 已写入 `/tmp/fb/ids.json`：`{"course_a":{"material":2,"assignment":2},"course_b":{"material":3,"assignment":3}}`。

## 整体感受

登录、课程列表、发作业这些步骤顺，错误码和文案大多可读。最卡的是讲义：上传后两秒内就失败了，只说“请检查嵌入服务配置”，我作为教师没法处理，助手因此也无法带来源，整条“讲义到问答”的主线没走通。其次是过期截止时间居然能发布，而且发布后无法删除作业和资料，试错的代价会留给学生。助手回复不论问什么都是同一段，看不出有没有查资料。
