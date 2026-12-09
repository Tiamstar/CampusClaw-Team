# 课程资料、索引与检索

写给上传讲义的教师和维护索引队列的开发者：说明资料上传后如何异步建立索引、检索怎样只在本班范围内命中并带来源、任务失败或教师撤权时旧索引怎么处理。

## 规则

- 教师上传资料后，HTTP 请求只写资料记录和一条排队任务，返回 202，不在请求里解析文件或调用嵌入模型。解析、切片、向量化由 `index-worker` 容器完成。
- 检索只查本课程、`KnowledgeEntry.status='ready'` 且片段 `ready` 的内容。学生只能在自己所属的班检索；命中必须带资料标题、片段位置和下载/预览链接，没有命中就如实返回“未命中”，不让模型编造。
- 重建索引期间，旧片段仍存在于数据库，但资料状态已不是 `ready`，所以不参与检索。这是有意的：避免新版本资料被旧片段的内容回答。原图谱、复习和诊断依据可能因此失效，原记录不删除。
- 同一资料同一时刻只有一个活动任务（`queued`/`running`）；索引任务的管理、查看、取消、重试都只限该课程当前教师。学生只看到状态概要。
- 上传文件保存后不可变。任务在领取、每个嵌入批次和生效前，都会检查发起教师仍是本课程教师、源文件元数据（文件 ID、路径、大小、课程）未变。

### 支持的格式

| 用途 | 格式 | 上限 |
| --- | --- | --- |
| 可上传、下载 | doc, docx, pdf, zip, xls, xlsx, ppt, pptx, txt, md, csv, png, jpg, jpeg, webp | 单文件 50 MiB |
| 可建立文本索引 | txt, md, csv, pdf, docx | 提取文本 ≤ 2,000,000 字符，≤ 1000 片，嵌入每批 ≤ 64 片 |
| 在线预览 | pdf、png/jpg/webp、docx（正文与表格）、txt/md/csv（≤ 2 MiB） | docx：≤ 2000 个压缩条目、解压合计 ≤ 50 MiB、正文 ≤ 500000 字符 |

不支持索引的格式仍可下载或预览，索引任务以 `unsupported` 失败并给出原因；不假装做过 OCR。切片默认每片 800 字符、重叠 80 字符；向量必须是 2048 维有限数值，数量与模型一致。

## 接口

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/materials/` | GET | 课程成员；列表含 `index_status`（`ready`/`queued`/`running`/`failed`/`cancelled`/`pending`/`untracked`）。教师还得到 `index_task`，学生的错误文案统一为“知识索引未完成，请联系任课教师”。非成员 404 |
| `courses/{id}/materials/` | POST | 仅教师；multipart `file`、`title`（≤ 200 字）、可选 `request_key`；202 返回资料与任务 |
| `materials/{id}/` | DELETE | 仅任课教师；204，同时删除片段、向量、索引任务、附件记录与上传文件。有 `queued`/`running` 索引任务返回 409“请先取消索引任务或等待完成后再删除”；被知识图谱引用返回 409“请先在图谱中解除关联”；学生 403；非成员或不存在 404。写审计 `material.delete`。前端没有删除按钮，只有接口 |
| `materials/{id}/reindex/` | POST | 教师；重建单份资料，可带 `request_key`，没有则服务端生成随机值；202 |
| `courses/{id}/knowledge/reindex/` | POST | 教师；批量重建，`request_key` ≤ 75 字符，每份资料用 `{key}-{资料ID}`；已有活动任务的资料返回其现有任务，一份失败不阻断其他；202 |
| `materials/{id}/index-tasks/` | GET | 教师；历史任务，`?page=` 1–10000，每页 20 条，`has_more` 指示下一页 |
| `index-tasks/{id}/` | GET | 教师；任务详情，只读。学生 403 |
| `index-tasks/{id}/` | POST | 教师；`{"action":"cancel"|"retry","expected_revision":n}`；`retry` 返回 202 与新任务 |
| `courses/{id}/knowledge/search/` | GET | 课程成员；`q`、`mode=keyword|vector|hybrid`（默认 hybrid），最多 10 条；无命中时 `answer` 为固定的未命中文案；`q` 含 NUL 字符返回 400。非成员 404 |
| `materials/{id}/preview/` | GET | 课程成员；已索引文本的 HTML 预览，沙箱 CSP；未索引 404 |
| `files/{id}/preview/` | GET | 有权访问该文件者；原文件预览，不支持的格式 415，无法解析 422 |
| `files/{id}/download/` | GET | 有权访问该文件者；`Cache-Control: no-store` |

路由全表见 [api.md](../api.md)。删除前先取消排队或运行中的索引任务；文件在数据库提交之后才从存储里删除，存储删除失败只记日志，不让请求失败。

### 幂等与冲突

- `request_key` 须为 1–100 位字母、数字、下划线或连字符，在“教师 + 课程”范围内唯一。同键同内容返回原资料与任务（仍 202）；同键内容不同返回 409。上传的内容摘要由文件字节、文件名和标题共同决定，所以网页在失败重试时保留同一个 key，改了文件或标题才换新 key。
- 同键不能跨操作复用，也不能把重试任务的键当作新任务的键。
- 已有活动任务时再次入队返回 409；`expected_revision` 与任务当前 `revision` 不一致返回 409，页面应刷新状态。
- 取消仅限 `queued`/`running`，重试仅限 `failed`/`cancelled`，否则 409。

## 状态与失败路径

任务状态 `queued → running → succeeded | failed | cancelled`；`phase` 依次为 `queued`、`read_source`、`extract`、`embed` 和终态。每次变化 `revision` 加 1，并追加到 `events`。

| `error_code` | 含义 |
| --- | --- |
| `file_limit` | 文件超过 50 MiB |
| `unsupported` | 格式不可索引 |
| `parse_failed` | 文件损坏或加密 |
| `empty` | 没有可索引文本（扫描件需先提供可搜索文本） |
| `text_limit` / `chunk_limit` | 提取文本超过 200 万字符 / 切片为空或超过 1000 片 |
| `embedding_invalid` | 向量数量、维度、数值无效，或任务内嵌入模型变化 |
| `timeout` | 执行超过 150 秒，或保存时租约已过期 |
| `dependency_auth` / `dependency_rate_limit` / `dependency_failed` | 嵌入服务 401/403、429、其他失败；配置了真实模型提供方却没有配置嵌入服务时也是 `dependency_failed` |
| `file_unavailable` | 读取资料文件失败 |
| `permission_or_source` | 发起教师权限或资料归属在执行中变化 |
| `interrupted` | 任务被取消、超时或发起教师权限被撤销 |
| `worker_interrupted` | 租约过期，被恢复流程标为失败 |
| `persist_failed` | 保存索引时数据库失败，原片段保留 |

错误消息只返回上述受控分类，不含原始异常、地址或令牌。

### 执行与恢复

- `index-worker` 每 2 秒扫描，每轮最多认领 5 个排队任务（按 ID 顺序）；`python manage.py process_index_tasks --loop`。容器内存上限 1 GiB，使用后端同一镜像和数据库，没有额外队列服务。
- 执行窗口 150 秒，租约 180 秒。总时限由 Linux 主线程的 `SIGALRM` 保证（覆盖 PDF 解析），每个嵌入批次再用剩余时间限额。解析用的临时文件放在容器独立的临时目录，上传卷只读，避免同名资料并发覆盖。
- worker 退出后队列仍在数据库，重启继续领取。租约过期的 `running` 任务被转为可重试的失败，不自动重新收费。健康检查验证数据库连通，并在存在租约已过期的 `running` 任务时报不健康；`queued` 不算成功。
- 完成时的锁顺序固定为 `Course → 任务 → KnowledgeEntry`，外部请求（嵌入）都在事务外。切片与向量的整体替换在同一个事务内；保存失败回滚，旧片段保留。
- 迟到的结果：生效前对比租约令牌、状态和期限，取消或已被恢复的任务不能覆盖新索引，迟到的失败也被忽略。
- 取消立即进入终态并释放活动任务位置，重试新增一条记录；已发出的嵌入请求无法撤回，取消不是外部费用回滚。
- 教师被撤权或换班：旧执行仍按原发起教师校验，未通过则结果不生效；新的当前教师可以重试，重试任务属于新教师。资料移到别的班不会改变他班索引。
- 前端：课程资料页每 4 秒刷新活动任务，离开课程或退出时停止；刷新失败保留原状态并给出重试，不把网络错误当业务失败；跨课程迟到的列表响应丢弃；历史上 `pending` 且没有任务的资料显示“尚未建立索引”。

### 检索

- `keyword`：PostgreSQL `pg_trgm` 相似度（`%` 运算符）。`ready_chunk_text_trgm` 是只覆盖 `status='ready'` 的 GIN 索引（迁移 0020），性能影响见 [reports/bench.md](../../reports/bench.md)。相似度无命中时（短中文查询在长片段里相似度很低）退到子串匹配 `ILIKE`，仍限定本课程和 `ready` 片段，`%`、`_` 按字面处理。
- `vector`：余弦相似度，低于 0.35 的片段丢弃；嵌入服务不可用时返回 503。
- `hybrid`：关键词与向量各取 3 倍候选，用 RRF（`1/(60+名次)`）融合后截取。嵌入服务不可用时降级为只用关键字结果，返回 200，因此学生不会因为嵌入服务故障看到 503。
- 检索参数含 NUL 字符返回 400“检索内容含有不支持的字符”，空查询返回 400。
- 对话里的知识库检索取前 4 个片段；`search_course_knowledge` 工具和 `knowledge/search/` 取 10 个；解题引导任务用 `keyword` 取 5 个、每片段截取 3000 字，不额外调用嵌入。详见 [coursework](coursework.md)。
- `pg_trgm` 对长自然语言问句的召回有限，见下方已知限制。

### 嵌入：mock 与真实提供方

| 条件 | 嵌入行为 |
| --- | --- |
| `MODEL_PROVIDER=mock`（默认），`EMBEDDING_*` 全空 | 用确定性哈希向量：小写单词加字符二元组做特征哈希，模型名 `mock-hash-2048`，2048 维。文本重合多则余弦相似度高，但不是语义向量。讲义可以变为 `ready`，检索可用 |
| `EMBEDDING_BASE_URL`、`EMBEDDING_MODEL`、`EMBEDDING_API_KEY`（或 `MODEL_API_KEY`）配齐 | 调用该嵌入服务，返回维度须等于 `EMBEDDING_DIM`（默认 2048） |
| 真实模型提供方，但没有配齐嵌入服务 | 索引任务以 `dependency_failed` 失败，向量检索返回 503；不静默改用哈希向量 |

mock 向量只让演示环境不依赖外部服务。要看语义检索的效果，需要配置真实嵌入服务并重建索引。用例 `core.test_mock_embedding`。

## 数据

| 表（模型） | 说明 |
| --- | --- |
| `Material` | 资料记录，指向 `StoredFile` |
| `KnowledgeEntry` | 每份资料一条，`status`：`pending`/`ready`/`failed`；保存解析出的 `body_text` 与 `content_hash`（原文件 SHA-256） |
| `KnowledgeChunk`、`ChunkEmbedding` | 片段与 2048 维向量（迁移 0004） |
| `MaterialIndexTask` | 迁移 0017。唯一约束：`(course, requested_by, request_key)`；`one_active_material_index`（同一资料仅一个 `queued`/`running`） |

任务记录请求号、来源文件元数据、嵌入模型名、阶段时间和重试父任务。审计动作为 `index.enqueue` 和终态 `index.succeeded`/`index.failed`/`index.cancelled`，只含元数据。

## 配置

嵌入服务使用独立的 `EMBEDDING_*` 变量，与聊天模型分开，见 [configuration.md](../configuration.md)。索引相关的容器清单与内存上限见 [deployment.md](../deployment.md)。

## 如何验证

```bash
# 后端回归（先 make prepare）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_index_tasks core.test_keyword_index --noinput

# 单独复跑事务与并发用例
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_index_tasks.IndexTaskTests.test_parallel_claims_do_not_duplicate_execution core.test_index_tasks.IndexTaskTests.test_failed_rebuild_keeps_old_chunks_and_atomic_persist_rolls_back --noinput

# 前端
cd frontend && npx vitest run tests/materialIndex.test.ts

# worker 健康检查（Compose 已启动）
docker compose exec index-worker python manage.py process_index_tasks --health
```

`index_material()` 不是管理命令，而是 `core/agent_runtime.py` 里的同步函数，只被 `verify_lesson6` 命令调用做实际模型验证；HTTP 路径全部走队列。不要对同一份资料同时运行 `verify_lesson6` 和后台任务。

证据：事务边界与并发见 [reports/risk-transaction.md](../../reports/risk-transaction.md) 和 [reports/risk-concurrency.md](../../reports/risk-concurrency.md)；授权见 [reports/risk-authz.md](../../reports/risk-authz.md)；GIN 索引前后查询耗时见 [reports/bench.md](../../reports/bench.md)。

## 已知限制

- mock 嵌入是哈希向量，不是语义向量：换一种说法的同义问题可能检索不到，只有关键字或字符二元组重合时才命中。
- 配置了真实模型提供方却没有配置嵌入服务时，索引失败而不降级，见上文“嵌入”小节。
- 不做 OCR 和扫描 PDF 识别；doc/xls/ppt 等旧 Office 格式只能下载。
- 删除资料只有接口，前端没有按钮。
- `SIGALRM` 总时限只在 Linux 容器的主线程生效，原生 Windows 不支持运行 worker。
- 1000 个片段仍逐条插入，持久化阶段较慢；没有对大批量上传做压测。
- 关键词检索对长自然语言问句召回低；短中文查询有子串兜底，长问句没有。引导任务只用 `keyword`，因此可能返回“资料未命中”。
- 保证的前提：系统时钟与 PostgreSQL 正常，文件只通过应用写入；直接改库或底层文件不在幂等保证内。
