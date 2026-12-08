# 成绩册、学情与诊断报告

写给配置成绩的教师、对接这三项功能的开发者和验收者：说明总评怎么算、什么时候能发布给学生、学情指标用哪些证据，以及 AI 诊断报告从生成到发布要经过哪几道人工确认。通用的评分公式、锁顺序与"AI 草稿 → 教师确认"模式写在 [architecture.md](../architecture.md)，路由权限总表在 [api.md](../api.md)，课程数据 MCP 工具见 [mcp.md](mcp.md)。

## 成绩册

### 规则

- 教师在“成绩册”里配置 1–50 个成绩项（作业或已发布的测验）和百分比权重。权重合计必须恰好 100，每项大于 0 且至多两位小数。重复来源、他班来源、草稿测验、满分不大于 0 的作业都被拒绝。
- 策略保存需要 `expected_revision`，在课程行锁内写入。`GET` 在没有策略时返回内存里的空对象，不建行。
- 取分规则（公式见 [architecture.md](../architecture.md#评分与统计公式)）：作业取最新提交，补交后未批改就显示待复核，不回退旧分；测验取最高的已复核总分，并列取较晚提交；随机卷使用各自快照的满分。
- 缺交、缺考、待复核、分值越界各有独立状态，该生总评为空。系统没有“缺交记零”的开关；要给缺交学生发完整总评，教师须先补充可回查的正式评分来源。原因：隐式记零会改变学生成绩，必须由教师留下来源。
- 教师显式生成快照。快照不可变，记录策略版本、来源记录、评分版本、满分、权重、学生行和总评，并带数据指纹。同一份数据重复生成返回已有快照（`unique_grade_snapshot`）。
- 发布要求全班每个来源都已完整、已公开，否则 409。原因：避免成绩册绕过作业与测验自己的发布开关泄露未公开分数。
- 学生只得到本人一行的已发布快照，不能读全班、改策略、生成、发布或导出；学生响应里的指纹只针对其本人可见内容。
- 来源、策略、成员或姓名任何一项变化都会使整份快照 `stale`。`GET` 时重新计算指纹，学生端隐藏过期快照；教师仍可回看、撤回、导出或重新生成。代价：一名学生的来源变化会让未受影响的学生暂时也看不到旧总评。

算例：作业 40/50 占 40%，测验 48/50 占 60%，总评 = 0.8 × 40 + 0.96 × 60 = 32 + 57.6 = 89.60。

### 导出

`grade-snapshots/{id}/export/` 返回 XLSX，内容与指定快照逐项一致：生成时间、指纹、策略与评分版本、各项满分与权重、缺失状态、是否已过期。所有单元格都是 `inlineStr` 文本，姓名或标题以 `=` 开头也不会变成公式；XML 转义并过滤非法控制字符；响应 `Cache-Control: no-store`。文件是可读取的明细，不含可执行 Excel 公式。

### 接口

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/grade-policy/` | GET / PUT | 教师；PUT 体为 `expected_revision` 与 `items`（`kind`、`source_id`、`weight`），修订冲突 409 |
| `courses/{id}/gradebook/` | GET | 教师得到当前计算结果与最近 20 份快照；学生得到本人一行的已发布快照，没有则为空 |
| `courses/{id}/gradebook/` | POST | 教师；生成快照，新建 201，已存在 200，无策略 400 |
| `grade-snapshots/{id}/publication/` | POST | 教师；`{"published": true/false}`，来源已变 409，存在缺分、待复核或未公开来源 409 |
| `grade-snapshots/{id}/export/` | GET | 教师；XLSX 下载 |

单项状态 `finalized / awaiting_review / in_progress / missing / invalid_score`。迁移 `0012` 新增策略与快照两张表，不改教学数据。

## 学情

### 取证规则

学情（个人掌握度、班级薄弱点、趋势）由 `learning_service.py` 唯一计算，学情页、知识图谱着色、复习路径、诊断报告和 MCP 工具共用它，不另写算法。

| 规则 | 说明 |
| --- | --- |
| 证据来源 | 本课程已提交且 `finalized` 的测验答卷，逐题取分；作业成绩不进入掌握度 |
| 可见范围 | 默认只含 `grades_published` 的测验。教师传 `include_unpublished=true` 才含未公开评分，响应带范围标记；学生传该参数 403 |
| 时间窗口 | `[start, end)`，必须带时区，统一为 UTC，窗口大于 0 且不超过 366 天，缺省为最近 90 天。未知参数 400 |
| 同题取最近 | 窗口内按提交时间、答卷 ID 升序，学生 + 稳定题目 ID 取最后一条有效评分。分值非有限数、满分不大于 0、得分越界的记录跳过 |
| 标签冻结 | 知识点归属使用试卷快照里当时的标签。知识点改名后证据里仍显示原标签；后来的题目修订去掉标签，不会恢复旧标签；多标签题对每个知识点各计一次；他班标签忽略 |
| 空证据 | 有效题为 0 时掌握度为 null（未知），不当 0，也不进班级均值 |
| 趋势 | 从窗口起点每 7 天一桶，每桶内同题取最近评分，按有标签题目的得分率计算；各桶独立，不累计；无样本的桶为 null |
| 数据版本 | 结果带窗口、计算策略串和对可见数据计算的 `data_version`。改分、撤公开、标签改名、权限变化都会反映在下一次读取 |

掌握度公式与三档阈值见 [architecture.md](../architecture.md#评分与统计公式)。阈值只是标签启发式，页面同时展示有效题数与逐题评分证据（测验、答卷、题目修订、评分版本、是否公开）供回查。

### 接口

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/learning/` | GET | 参数 `start`、`end`、`student_id`、`include_unpublished`。教师可查全班（`class_points` + 每名学生）或指定学生，学生 id 不在本课程 404；学生只能查本人，指定他人 403。不创建记录、不调用模型 |

课程数据 MCP 的 `get_grades`、`get_quiz_statistics`、`get_knowledge_mastery` 分别复用 `authorized_grades`、`quiz_statistics`、`authorized_learning`，权限与上表一致，协议细节见 [mcp.md](mcp.md)。

## 学情诊断报告

教师为某位学生选择最长 366 天的窗口，系统在后台读取证据、让模型写出结论草稿，教师逐条复核后才发布给该学生。报告不改变正式成绩，也不自动发布。

### 任务与依据

- 教师创建任务（`POST diagnostic-reports/`，201），状态 `queued`。同一教师、学生、课程同时只能有一个 `queued/running` 任务（409）。`forum-worker` 每分钟最多认领 3 份；阶段依次为 `read_evidence → generate_findings → render_exports → awaiting_review`，模型与 PDF 制作在事务外。
- 教师可取消排队、运行中或草稿状态的报告。运行超过 5 分钟的任务由扫描标记失败。回写事务按 `Course → 报告` 加锁，并再次核对教师身份、设置版本、学生成员资格和依据指纹；取消后到达的结果不生效。
- `diagnostic-settings/` 的 `GET` 返回已有值或内存默认值，不建行；`PUT` 需 `enabled` 与 `expected_revision`。停用后不能新建任务；配置变化或教师被撤权，使运行中结果不能进入复核，并阻止旧草稿发布。已发布报告不会因技能停用而自动撤回，发起教师可显式撤回。
- 依据（`basis`）：目标学生已公开的正式评分与冻结标签、已批准图谱、资料当前哈希与文件是否存在、当前成绩策略及该生的已发布成绩项。未公开评分不进入模型或报告，未知不当 0。只有测验答案公布时间之后，才读取该生的文本、选择、填空作答；不发送题库答案键、题目正文、图片字节或其他同学数据。报告从得分推不出具体失分原因，也不这么写。
- 技能 `learning-diagnosis@1.0.0` 用现有模型网关，模型只输出结构化观察、建议和评分引用，不评分、不调用工具、不决定学生资格。每条结论必须关联本课程有正式评分的节点，并引用该节点真实的答卷、题目或评分修订；未知节点、空引用、伪造引用、重复节点、超长文字整体拒绝。没有证据就不调用模型，生成“暂无证据，不作诊断”的报告。

### 复核、版本与导出

- 教师可修改观察与建议，写明理由（≤ 500 字）后生成新的不可变 `DiagnosticVersion`；模型原草稿保留。
- `review` 必须携带 `checked_point_ids`（覆盖全部结论）、理由和 `expected_revision`；`publish` 是独立请求，只允许已复核的当前版本，教师修订后强制重新复核。页面有未保存修订时禁用复核与发布。
- HTML 与 PDF 都由同一份内容、版本和 `content_hash` 生成，响应头 `X-Report-Version`、`X-Report-Content-Hash` 一致；PDF 另有字节哈希。内容含窗口、数据版本、公开成绩项与权重、知识点得分率与样本量、未知提示和具体答题引用。PDF 嵌入中文字体（镜像里的 `fonts-noto-cjk`），逐行测量宽度、自动换行、分页并带页码。HTML 无脚本和外部资源，文本转义。
- 导出没有公开直链，每次请求重查成员与对象权限；响应 `no-store`、`nosniff`，HTML 带 CSP `sandbox`。
- 发起教师可按每页 20 条回看版本、理由与历史 HTML/PDF，页面提示旧稿可能含已纠正的错误；学生只看自己的已发布版本，请求其他版本 403。
- `withdraw` 立即阻止学生读取正文与导出，报告回到 `draft` 并需要重新复核。
- 窗口内评分、作答公开状态、图谱或资料变化使报告过期：隐藏旧正文与导出（409），禁止发布，数据库保留历史。只有发起教师能管理自己的任务，同课其他教师不能互改。

### 接口

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/diagnostic-settings/` | GET / PUT | 教师 |
| `courses/{id}/diagnostic-reports/` | GET | 教师看本人发起的（每页 20 条）；学生看本人已发布的 |
| `courses/{id}/diagnostic-reports/` | POST | 教师；体 `student_id`、可选 `start`、`end`；其他字段 400；201 |
| `diagnostic-reports/{id}/` | GET | 发起教师，或目标学生且已发布、依据未过期 |
| `diagnostic-reports/{id}/action/` | POST | 发起教师；`action` 取 `review / publish / cancel / withdraw` |
| `diagnostic-reports/{id}/revise/` | POST | 发起教师；仅限依据有效的草稿，体含修订后的 `claims` 与理由 |
| `diagnostic-reports/{id}/versions/` | GET | 发起教师；每页 20 条 |
| `diagnostic-versions/{id}/html/`、`.../pdf/` | GET | 同报告的可见规则，且只有已发布版本对学生可见 |

### 限额

| 项 | 上限 |
| --- | --- |
| 分析窗口 | 366 天 |
| 知识点数 | 100；有评分的节点 30 |
| 有效题数 | 200 |
| 结论数 | 30；每条观察、建议 ≤ 1200 字；每条引用 ≤ 200 个 |
| 模型 | 总时限 60 秒，输入 ≤ 100000 字符，输出 ≤ 50000 字符 |
| PDF | ≤ 6 MiB |
| 每轮认领 | 3 份；运行 5 分钟判失败 |

迁移 `0015` 新增诊断设置、报告、版本三张表。

## 状态与失败路径

| 报告 `status / phase` | 含义 |
| --- | --- |
| `queued` | 等待 worker |
| `running` / `read_evidence → generate_findings → render_exports` | 执行中 |
| `draft` / `awaiting_review` | 草稿待复核；`review` 后 phase 变 `reviewed` |
| `published` | 学生可读已发布版本 |
| `failed`、`cancelled` | 终态；失败原因脱敏，需教师重新发起 |

| 失败情形 | 结果 |
| --- | --- |
| 模型超时、格式错误、引用校验失败 | 报告 `failed`，不产生草稿，正式成绩不变 |
| 运行期间教师被撤权、技能停用、依据变化 | 迟到结果被丢弃，报告 `failed`，原因“依据、技能配置或权限已变化” |
| 成绩撤回或改分后 | 已发布报告 `stale`，对学生隐藏，教师需重新生成 |
| 并发修改 | `expected_revision` 不一致 409 |

## 如何验证

先 `make prepare`，再运行：

```bash
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock backend \
  python manage.py test core.test_gradebook core.test_learning core.test_diagnostic core.test_data_mcp --noinput
cd frontend && npx vitest run tests/gradebook.test.ts tests/learning.test.ts tests/learning-summary.test.ts tests/diagnostic.test.ts
```

| 范围 | 用例 |
| --- | --- |
| 成绩册 | `core.test_gradebook`：GET 不写库、权重与版本冲突、Decimal 快照与幂等、来源撤回使快照失效、缺分不记零、Excel 无公式节点、满分降低不发布越界成绩 |
| 学情 | `core.test_learning`：同题取最近、冻结标签、未知与未公开不当 0、班级按人平均、窗口边界与时区、撤权拒绝、他班与非法分值排除 |
| 诊断 | `core.test_diagnostic`：GET 无写、无证据不调模型、答案键不入快照、引用校验、取消/停用/撤权的迟到结果、过期隐藏与阻止发布、修订不可变与重新复核、中文 PDF 多页 |
| MCP | `core.test_data_mcp`：与页面同一结果、逐次重查权限 |

证据与记录：

- 成绩册 → 学情 → 图谱 → 复习计划 → 论坛草稿在保留数据上的只读回查（含 89.60 总评与 0.96 掌握度）见 [reports/retained-chain.md](../../reports/retained-chain.md)；两名学生并发联调见 [reports/x01.md](../../reports/x01.md)。
- 夹具基准总评 87.00 / 57.00 的构造与复算见 [acceptance.md](../acceptance.md) 和 [reports/acceptance-fixtures.md](../../reports/acceptance-fixtures.md)。
- 全部证据索引见 [reports/README.md](../../reports/README.md)。

## 已知限制

- 教师读取成绩册时，每次请求都重算全班全部来源（`gradebook_service.collect`），学情接口也同步加载窗口内全部答卷。班级规模增大后响应时间线性增长，没有大班压测，也没有异步导出。
- 掌握度只来自测验题目的知识点标签；作业分数没有题级标签，不参与。
- 没有“缺交记零”开关：教师想发布含缺交学生的完整总评，只能先补正式评分。
- 作业取“最新提交”而不是“最高分”；学生补交一份较差的作业会降低总评。
- 诊断指纹包含整个课程图谱，与目标学生无关的节点变化也会使报告过期，需要重新生成。
- 诊断的 PDF 以二进制存库，每份报告的每个版本都保留，没有保留期限和清理策略；每份报告还要重算依据，复杂班级的列表可能较慢。
- 下载到本地的 HTML/PDF 无法远程撤销。
- 引用校验只证明引用存在，不证明结论正确。真实模型曾把“题 5 得 8/10”写成“失分 8 分”，引用有效而措辞错误，被教师在复核时改为“距满分差 2 分”；所以每条结论都要求教师逐条勾选。
- 评分写入口（测验改分）只锁 `Quiz` 与答卷、不锁课程，诊断与成绩快照只能靠依据指纹的过期检查拦截并发变更，没有跨对象强串行；诊断没有多进程并发压测。
- 成绩册的跨班并发写入、大班导出和公网环境均未验证。
