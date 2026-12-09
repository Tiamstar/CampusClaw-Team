# 可观测性：用量、耗时与运行告警

写给任课教师和运维者：说明课程“教学技能”页能看到哪些指标、每个数字怎么算，以及告警何时触发和恢复。几项指标口径容易被误读，所以每项都写明起止点和排除项。

## 能看到什么

教师在“课程 → 教学技能 → 教学技能运行监控”选择 1、6、24 或 168 小时窗口，页面每 10 秒刷新（卸载时停止，响应序号防止旧窗口覆盖新窗口）。学生没有监控入口。

| 内容 | 数据来源 | 粒度 |
| --- | --- | --- |
| 三项教学技能的调用数、成功/失败、用量、模型平均与 P95 | `ModelCall` | 窗口汇总 |
| 排队/执行中任务数、最长排队时间 | `CourseworkTask` | 当前值 |
| 排队曲线 | `SkillMetricSample` | ≤ 6 小时窗口为分钟采样；24/168 小时为每小时平均 |
| 技能耗时曲线：模型耗时；任务总耗时、处理、排队 | `ModelCall`、`CourseworkTask` | 1/6 小时 5 分钟桶；24/168 小时小时桶 |
| HTTP 耗时：按路由模板 + 方法 + 是否流式分组 | `RequestMetric` | 同上；最多 50 组，超出有截断提示 |
| 告警状态与最近 50 条状态变化 | `SkillAlert`、`SkillAlertEvent` | 近 15 分钟规则 |

曲线图点带时间和样本数，并提供精确值表；空桶断线，不补零。队列柱高在界面上封顶显示 5 项，悬停可看实际值。

## 接口

| 路由 | 方法 | 权限与行为 |
| --- | --- | --- |
| `courses/{id}/skill-monitor/?hours=1\|6\|24\|168` | GET | 仅本班教师；学生 403，非成员 404，`hours` 非法 400（默认 24）。只汇总，不含提问、答案或模型正文；GET 不触发模型、队列扫描或业务写入（响应结束后可写遥测） |
| `courses/{id}/audit-events/?limit=&before=` | GET | 仅本班教师；`limit` 1–100（默认 50），`before` 为游标；字段定义见 [security.md](../security.md) |
| `courses/{id}/coursework-settings/` | GET / POST | 三项技能开关，见 [coursework](coursework.md) |

审计事件另可在运维 shell 用 `python manage.py audit_events --actor <ID> --skill <技能> --minutes <1-10080> --limit <1-1000>` 按操作人、技能和时间窗读取。

## 指标口径

### 模型用量（`ModelCall`）

只存元数据：提供方、模型名、状态、耗时、令牌数，不存地址、密钥、提示词、问题、答案或模型正文。`skill_id` 为三项教学技能之一、普通对话的 `course-assistant@1.0.0`，或其他旧流程的 `unclassified`；教师面板只展示三项教学技能，不混入后两者，也不把“绑定了但没执行”的技能记成业务调用。

| `usage_state` | 含义 |
| --- | --- |
| `complete` | 网关在流式末尾上报了输入与输出令牌 |
| `partial` | 只上报了一部分，单列，不计入总量 |
| `missing` | 没有上报（保存为 null，不当作 0） |
| `invalid` | 数值非法、累计值下降、总量与输入+输出不一致，令牌字段清空 |
| `mock` | 演示提供方，不计入真实耗时和覆盖率 |

- 流式帧里的 usage 是累计快照，重复快照不相加。
- OpenAI 兼容接口的 `prompt_tokens` 已含缓存读取；Anthropic 的 `input_tokens` 不含缓存，按 `input + cache_read + cache_creation` 计入输入。
- 只汇总 `complete` 的令牌；不计算费用，不统计 Embedding，不回填旧任务。审计的 `tokens` 仅在 `complete` 时填写。
- 模型调用成功与业务结果校验失败分开记录。
- `running` 超过 10 分钟的记录被监控进程标为 `interrupted`（`usage_state=missing`），不伪造令牌或成功。
- 消费方提前关闭流时，调用记为 `cancelled`（`consumer_closed`）；已经发出的调用费用无法撤回。

### 技能耗时与业务指标

- 模型耗时：非 mock 的 `ModelCall.duration_ms`，平均与 P95 都从原始样本计算（`PERCENTILE_CONT`），不对各桶 P95 取平均。
- 任务总耗时：从任务创建到后台产出、失败或取消，含排队、检索和输出校验，不含教师后续复核。曲线包含演示和失败/取消的任务；模型曲线排除 mock。
- 处理耗时、排队耗时：依赖 worker 领取时的 `started_at`（迁移 0022 新增）。旧任务没有领取时间，保持未知，不补零。
- 业务失败率 = 失败任务 /（已结束任务 − 取消任务）。取消不计入失败，单独计数。
- 用量覆盖率 = `complete` 调用数 / 非 mock 调用数。

### HTTP 耗时（`RequestMetric`，迁移 0022）

| 项 | 规则 |
| --- | --- |
| 起止 | 从请求进入中间件到响应内容被消费完。流式响应包含模型等待与传输；不是首字延迟 |
| 排除 | 非流式只度量到服务器生成响应，不含代理、客户端网络和浏览器渲染 |
| 结果 | `completed`/`closed`/`error`；关闭和传输异常单列，不进入耗时分位数；HTTP 200 不等于业务或模型成功 |
| 存储字段 | 请求号（唯一）、路由模板、方法、状态码、课程、是否流式、结果、起止时间。不存具体 URL、查询串、请求体或用户 |
| 课程归属 | 只取 URL 解析出的资源 ID，经服务器端对象关系找到课程。无资源 ID 的集合/平台接口归属为空，所以课程面板不是平台全部流量 |
| 一次性 | 同一响应在完成、关闭、异常、取消时只记一次；未开始消费就关闭也会记为关闭 |
| 失败隔离 | 遥测写库失败只写脱敏警告，不阻断业务响应 |

原 `AuditEvent.duration_ms` 只测到响应头，与 `RequestMetric` 不混用，也不回填。

## 告警

三条规则，窗口均为近 15 分钟，阈值写在 `skill_monitor.RULES`，对每个（课程，技能）分别评估：

| 规则 | 条件 | 最小样本 |
| --- | --- | --- |
| `failure_rate` | 业务失败率 > 20% | 至少 5 个非取消的已结束任务 |
| `model_p95_ms` | 非 mock 模型 P95 > 15000 ms | 至少 5 个有耗时的调用 |
| `queue_age_seconds` | 当前最老排队 > 60 秒 | 无排队任务时值为 0，视为正常 |

### 持续判定

- 连续异常达到触发时长才触发，连续正常达到恢复时长才恢复；触发/恢复时长和最大采样间隔由三个环境变量设置，默认值、取值范围见 [configuration.md](../configuration.md)。时长允许为 0（立即判定），最大采样间隔不得小于 30 秒；非法配置明确报错，不回退默认值。
- 样本不足时观察为“未知”：清除持续候选，保持当前已触发状态，页面显示“样本不足（告警保持）”，数值显示横线。未知不能证明恢复。
- 策略变化（阈值、窗口、最小样本或三个时长任一变化，用签名比较）或采样间隔超过最大间隔，重新开始观察。系统时钟倒退时不推进评估。
- 触发前显示“持续异常观察中”，恢复前保持告警并显示“恢复观察中”。
- 只有真实状态转换才写 `SkillAlertEvent`，重复扫描不新增。从未异常过的规则不创建告警行，避免凭空历史。读取接口不扫描、不推进状态。
- 告警只在站内展示，没有外发通知。已有告警与历史不回填、不重分类。
- 评估由 `skill-monitor` 容器每 30 秒执行一次，所以实际转换时间可能比配置时长晚最多约一个扫描周期。

### 监控进程

`python manage.py monitor_teaching_skills --loop`（容器 `skill-monitor`，内存上限 256 MiB）。每次评估在 `SkillMonitorHeartbeat` 行锁内串行完成，多副本不会重复转换；心跳超过 120 秒，接口返回 `monitor_stale: true`，容器健康检查也失败（`--health`）。评估失败只记类别、不退出循环。

其他后台进程（forum-worker、index-worker、exam-worker、coursework-worker）见 [architecture.md](../architecture.md)。迁移：0019（`ModelCall`、告警、采样、心跳）、0022（`RequestMetric`、任务领取时间）、0024（持续候选、观察状态、策略签名）。

## 配置

| 项 | 位置 |
| --- | --- |
| 持续告警三个环境变量 | [configuration.md](../configuration.md) |
| 规则阈值、窗口、最小样本 | `backend/core/skill_monitor.py` 中的 `RULES`（未做成环境变量；它们是当前运行观察值，不是承诺的服务水平目标） |
| 容器清单与健康检查 | [deployment.md](../deployment.md) |

## 如何验证

```bash
# 后端（先 make prepare）：用量口径与告警、持续判定、HTTP 耗时聚合
docker compose run --rm --no-deps -e MODEL_PROVIDER=mock -e MODEL_NAME=mock-local backend python manage.py test core.test_teaching_monitor core.test_sustained_alerts core.test_latency_metrics --noinput

# 前端
cd frontend && npx vitest run tests/teachingMonitor.test.ts tests/latencyMetrics.test.ts

# 监控进程健康（Compose 已启动）
docker compose exec skill-monitor python manage.py monitor_teaching_skills --health

# 用已授权的合成夹具和真实模型复测三项技能与一次完整流式请求（需 MODEL_PROVIDER 非 mock）
docker compose exec backend python manage.py verify_latency --real --teacher <教师邮箱> --student <学生邮箱> --course-id <课程ID> --version-id <已发布且含失分项的合成提交版本ID> --output /tmp/latency-evidence.json
```

已归档的运行证据：

| 内容 | 结果 | 位置 |
| --- | --- | --- |
| 三项技能真实调用耗时 | 任务 15 批改总耗时 5623 ms（排队 59 ms）；16 错题讲解 12664 ms（排队 5551 ms）；17 解题引导 21823 ms（排队 14732 ms）。每个桶只有 1 个样本，不是容量数据 | [reports/latency-evidence.json](../../reports/latency-evidence.json) |
| 完整流式对话请求 | 状态 200，含 `message_end` 无错误事件；服务端 1993 ms，客户端 2003 ms | 同上 |
| 持续告警真实触发与恢复 | 失败率规则：连续异常 120.217 秒后触发，连续正常 120.231 秒后恢复，各 1 次；任务为不入队、不调用模型的合成终态记录 | [reports/sustained-alerts.md](../../reports/sustained-alerts.md)、[reports/sustained-alert-evidence.json](../../reports/sustained-alert-evidence.json) |
| 队列等待告警 | 停掉 `coursework-worker` 后学生提交引导任务，排队 81.1 秒，北京时间 05:52:40 触发；恢复 worker 后任务完成，05:53:10 恢复；重复扫描只保留这两条转换 | 本节（原交付记录的并入，运行库中保留采样与事件） |
| 三项技能真实用量 | 5 次调用（模型标识 `course-chat`）全部成功且网关完整上报，令牌合计 6671（817、1740、1334、1190、1590），无估算 | 本节（原交付记录的并入，运行库保留） |
| 七类自审 | 耗时监控的入口、业务、数据库、公共函数、错误、安全、性能 | [reports/review-latency-monitor.md](../../reports/review-latency-monitor.md) |

## 已知限制

- 窄屏：DOM 度量（页面宽 375、面板 295/295）无横向溢出，但移动端截图与 DOM 不一致，没有通过移动视觉验收，待手机或第二款浏览器复验。
- 失败率与 P95 规则只用夹具测试覆盖，没有制造收费的真实失败压力；没有容量或 SLA 结论。
- 进程被强杀时尚未结束的遥测会丢失；没有遥测长期留存配额和外部监控导出。
- 评估对所有课程串行扫描，课程数多时需要重新测容量。
- 告警只在站内展示；不发邮件或消息。
- 聚合依赖索引，但大班和长窗口查询没有做负载测试。
- 课程面板不含无资源 ID 的平台级流量。
