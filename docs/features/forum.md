# 答疑论坛

写给在课程里提问、回答的师生，以及维护答疑草稿和定时提醒的开发者：说明发帖、匿名、相似帖、"已解决"标记、教师待办提醒，以及教师借助 AI 起草带资料引用的回答（必须教师确认才发布）的规则、接口和失败处理。

## 规则

- **发帖与回复**：课程成员可发帖（标题 ≤ 200 字，正文 ≤ 20000 字）、回复（≤ 20000 字）、按知识点和关键词筛选。发帖前可查相似讨论；检索失败时仍可直接提问。
- **匿名**：帖子匿名只对同学隐藏作者，教师始终能看到作者；回复一律实名。表单会提示这一范围，避免学生误以为匿名帖里的回复也匿名。
- **治理**：教师可置顶、设精华，并在课程内新建知识点标签（独立稳定 ID，同步记入图谱版本，见 [knowledge-graph-and-review.md](knowledge-graph-and-review.md)）；已停用的知识点必须在图谱里恢复，论坛不会静默复活。
- **已解决**：提问者或教师可把某条回复标为解决，也可取消。标记只指向该帖内的回复，带 `expected_revision` 防覆盖。
- **@教师与未答复提醒**：发帖时 @ 的教师立即生成 `mention` 待办；帖子超过等待阈值仍没有教师回复，扫描为本课程全部教师生成 `unanswered` 待办。教师任何一条回复都会关闭该帖的待办。同一帖子、教师、原因只会有一条待办（唯一约束）。
- **等待阈值**：1–720 小时，默认 24；按真实经过时长计算，时区（默认 `Asia/Shanghai`，须是有效 IANA 名称）只用于页面显示日期。
- **AI 答疑草稿**：教师发起 → 检索本课程资料 → 模型只依据命中的片段起草 → 教师核对引用、编辑 → 勾选确认 → 公开为教师回复。学生不能调用，也读不到未公开草稿。模型只能输出回答和所引用的片段 ID，没有发布工具；是否发布始终由教师决定，因为引用有效不代表结论正确。

## 草稿的生成与校验

1. 用本课程 `ready` 资料做关键词检索，取前 5 个片段；中文问句在 C-locale 数据库里 `pg_trgm` 可能无命中，此时降级为"帖子标题或知识点名称（≥ 2 字）整段匹配"。仍无命中则直接得到 `no_evidence` 草稿，**不调用模型**。
2. 命中的片段逐个核对仍属本课程且为 `ready`，记下原文和 SHA-256，编号为"资料1…N"。
3. 模型须输出 `{"answer": Markdown, "source_ids": [片段ID]}`。服务端校验：JSON 有效；`answer` 1–20000 字；`source_ids` 都在本次检索结果内；正文里出现的"资料N"标记必须非空且全部属于已选片段；`source_ids` 为空则按"资料未覆盖"处理。总时限 45 秒，输出 ≤ 30000 字符，模型调用在事务外。
4. 公开前再比对一次片段哈希。资料被改动后，草稿里的引用显示"已失效"（`current=false`），发布返回 409，要求重新生成。已公开的回复保留当时的草稿、片段原文与哈希、模型名、技能版本（`forum-answer-draft@1.0.0`）、请求号和确认人，不会被后来的资料变化覆盖。

草稿状态：`running → awaiting_review | no_evidence | failed`，确认后 `published`。每个帖子同时只有一个 `running` 草稿（409）；生成期间课程设置被改动、教师被撤权，结果标为失败，不会公开。

### 失败分类

教师在草稿接口里看到 `error_code` 和固定的中文处理建议，不含异常原文、地址或模型输出。旧版本留下的失败记录显示 `legacy_unknown`，不回填猜测的原因。

| `error_code` | 含义 |
| --- | --- |
| `retrieval_error` | 资料检索失败，与模型故障区分 |
| `model_timeout` / `model_rate_limit` / `model_service` | 超时（含 45 秒总时限）/ HTTP 429 / 其他模型服务错误 |
| `output_limit` | 输出超过 30000 字符 |
| `invalid_json` / `invalid_schema` | 不是 JSON / 字段缺失、类型错误、长度越界 |
| `invalid_source` / `citation_labels` | 引用的片段不在本次检索结果内 / 正文引用标记与所选片段不一致 |
| `state_changed` / `permission_lost` | 生成期间课程设置变化 / 教师权限被撤销 |
| `interrupted` | `running` 超过 5 分钟，由定时扫描标记 |
| `internal_error` | 其他未知异常 |

任何 `failed` 草稿都不能发布；真正从 `running` 转为 `failed` 时写一条 `forum.draft.failure` 审计，只含对象、课程、操作者、请求号和分类。

## 接口

路由全表见 [api.md](../api.md)。非课程成员得到 404，角色不够得到 403。

| 路由 | 方法 | 角色与行为 |
| --- | --- | --- |
| `courses/{id}/forum/settings/` | GET / PUT | 成员可读；教师 PUT `draft_enabled`、`wait_hours`、`timezone`、`expected_revision`，过期 409；GET 不写库 |
| `courses/{id}/forum/points/` | GET / POST | GET 启用的知识点；教师 POST 新建（≤ 100 字），已停用同名返回 409 |
| `courses/{id}/forum/posts/` | GET | 每页 20，`next_page`；`q`（≤ 200 字，匹配标题、正文、回复，标题精确匹配排最前）、`author_role`、`status`（`open`/`resolved`/`answered`）、`point`；置顶优先，其后按时间倒序 |
| `courses/{id}/forum/posts/` | POST | `title`、`body`、`anonymous`、`point_ids`（≤ 20）、`mention_ids`（≤ 20，须是本课程教师）；多余字段 400 |
| `courses/{id}/forum/similar/` | GET | `q` ≥ 2 字；标题相似度 ≥ 0.15 或包含，最多 5 条；检索异常返回 `status=unavailable`，仍可发帖 |
| `courses/{id}/forum/todos/` | GET | 教师，仅本人待办，每页 20，含 `reason` 与 `closed_at` |
| `forum/posts/{id}/` | GET | 成员；匿名帖对学生隐藏作者 ID 与姓名 |
| `forum/posts/{id}/` | PATCH | `{"resolved_reply_id": id\|null, "expected_revision": n}`（提问者或教师）；或教师 `{"pinned": bool, "featured": bool}` |
| `forum/posts/{id}/replies/` | GET / POST | 每页 50；POST 成员回复，教师回复自动标记 `teacher_answer` 并关闭待办 |
| `forum/posts/{id}/drafts/` | GET / POST | 仅教师；GET 每页 20；POST 生成草稿，同步返回 201（含失败状态）；技能停用 409 |
| `forum/drafts/{id}/publish/` | POST | 仅教师；`body`（编辑后）+ `confirm=true`。重复发布且内容相同返回原回复；内容不同 409；技能停用、非 `awaiting_review`、无引用或引用已失效 409 |

锁顺序：`ForumSettings → ForumPost → ForumDraft`。回复和发布都持有帖子行锁，扫描按同一锁顺序逐帖判断，所以教师回复与"未答复"扫描并发时不会为已回复的帖子留下待办。

## 定时任务

`forum-worker` 容器运行 `python manage.py scan_forum_reminders --loop`，每 60 秒按顺序执行 5 项任务。容器名沿用最初只做论坛提醒的历史，实际职责如下：

| 顺序 | 任务 | 动作 | 详细规则 |
| --- | --- | --- | --- |
| 1 | 论坛提醒 | 把 `running` 超 5 分钟的草稿标为 `interrupted`；为超过阈值未答复的帖子生成待办；已有教师回复的帖子关闭待办 | 本文 |
| 2 | 到期交卷 | 把截止或已关闭测验里仍在作答的答卷按最后保存的答案交卷 | [quiz-and-question-bank.md](quiz-and-question-bank.md) |
| 3 | 复习计划 | 超 5 分钟的 `running` 计划标为失败，每轮处理最多 5 个排队计划 | [knowledge-graph-and-review.md](knowledge-graph-and-review.md) |
| 4 | 诊断报告 | 超 5 分钟的 `running` 报告标为失败，每轮处理最多 3 个排队报告 | [grades-and-learning.md](grades-and-learning.md) |
| 5 | 图谱恢复 | 超 5 分钟仍 `running` 的图谱候选抽取标为失败（"抽取中断，请重试"） | [knowledge-graph-and-review.md](knowledge-graph-and-review.md) |

每项独立 `try`：常驻模式下某一项抛异常只记录阶段名和异常类型（不含异常消息），其余照常；单次执行（不带 `--loop`）仍把异常抛给调用方，退出码非 0。五项仍是顺序执行，一项长时间阻塞会延迟后面几项。

## 数据

| 表（模型） | 说明 |
| --- | --- |
| `ForumSettings` | 每课程一条：开关、阈值、时区、`revision`（0010） |
| `ForumPost` | 含 `pinned`/`featured`、`revision`；`resolved_reply`、`resolved_at`（0030，`PROTECT` 外键） |
| `ForumReply` | `teacher_answer`；`draft` 为一对一外键 |
| `ForumDraft` | 状态、引用（片段原文与哈希）、模型、技能版本、请求号、`confirmed_by` |
| `ForumTodo` | `unique_forum_todo` `(post, teacher, reason)` |

## 配置

没有论坛专用的环境变量。模型协议见 [configuration.md](../configuration.md)，`forum-worker` 的容器定义见 [deployment.md](../deployment.md)。前端把未发布的提问和教师回复草稿存在当前标签页的 `sessionStorage`（按账号和课程区分），退出登录时清理，刷新不丢；帖子有稳定地址 `/courses/{id}/forum/posts/{postId}`。

## 已发现的缺陷与修复

| 现象 | 原因 | 修复 | 回归位置 |
| --- | --- | --- | --- |
| 草稿失败时教师只看到通用提示，无法判断该重试还是人工回复 | 失败文案不区分检索、模型、输出校验和权限变化 | 固定错误码与处理建议；旧失败标为 `legacy_unknown` 不回填 | `core.test_forum` 的 `test_invalid_model_outputs_have_safe_specific_failure_codes`、`test_retrieval_failure_is_distinct_from_model_failure`、`test_old_errors_are_not_backfilled_and_interruptions_are_recognizable`；见 [reports/forum-diagnostics.md](../../reports/forum-diagnostics.md) |
| 中文标题提问检索不到任何资料片段 | C-locale 数据库里 `pg_trgm` 对中文分词无命中 | 降级为标题/知识点短语整段匹配，仍限本课程 | `core.test_forum` 的 `test_chinese_phrase_fallback_stays_in_course` |
| 论坛提醒扫描抛异常后，到期交卷等后四项被跳过 | 五项扫描放在同一个 `try` 里 | 每项独立 `try` | `core.test_scheduled_tasks`；见 [reports/review-01.md](../../reports/review-01.md) |

## 已知限制

- 草稿生成依附 HTTP 请求（45 秒内同步返回），不是持久化队列；进程中途退出时由下一次扫描在 5 分钟后标为 `interrupted`。
- 检索只用关键词和标题短语，改写过的问题不保证召回；召回不足时如实返回"资料未覆盖"，由教师人工回复。
- `scan_reminders` 每分钟遍历全部帖子，帖子量很大时需要改成增量扫描；没有对大班级做容量压测。
- 引用片段有效只说明回答出自本课程资料，结论是否正确仍须教师核对。

## 如何验证

```bash
# 后端：论坛与定时任务（先 make prepare）
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_forum core.test_scheduled_tasks --noinput

# 前端
cd frontend && npx vitest run tests/forum.test.ts

# 单次执行 5 项定时任务（Compose 已启动），观察每项输出
docker compose exec forum-worker python manage.py scan_forum_reminders
```

证据索引见 [reports/README.md](../../reports/README.md)。直接相关的记录：[forum-diagnostics.md](../../reports/forum-diagnostics.md)（失败分类审核）与 [forum-diagnostics-evidence.json](../../reports/forum-diagnostics-evidence.json)、[review-01.md](../../reports/review-01.md)（定时任务故障隔离，含先红后绿命令）、[review-ux-forum-drafts.md](../../reports/review-ux-forum-drafts.md)（草稿恢复）、[review-forum-links.md](../../reports/review-forum-links.md)（帖子稳定地址）。
