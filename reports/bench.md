# 压测：k6 基线与检索索引优化

用 k6 对检索、作业查询、作业提交三个接口各跑 20 个虚拟用户、60 秒，对比加 GIN trigram 索引前后的 P95、吞吐和错误率。检索 P95 由 525.29 ms 降到 51.15 ms，错误率始终为 0。数据为 2026-11-16 同机单次测量，由 Codex 采集。

## 结果摘要

| 指标 | 优化前 | 优化后 | 说明 |
| --- | ---: | ---: | --- |
| 检索 P95 | 525.29 ms | 51.15 ms | 下降约 90.3%（`before20-search` → `afterstats20-search`） |
| 检索 req/s | 14.23 | 19.34 | 闭环脚本每轮思考 1 秒，吞吐被思考时间封顶，不是最大容量 |
| 检索错误率 | 0% | 0% | 业务断言失败 0 |
| 单条 EXPLAIN ANALYZE | 268.45 ms | 0.674 ms | 10016 个片段；见 `bench-plan-before.json` 与 `bench-plan-after-analyze.json` |

作业查询 P95 由 61.26 ms 变为 77.04 ms，没有收益，原样保留。提交与重放合并 P95 由 154.75 ms 变为 134.71 ms，只是单次差值，不作容量承诺。

## 改进与归因

| 项 | 内容 |
| --- | --- |
| 改进 | 迁移 `0020_ready_chunk_trigram`：部分 GIN 索引 `ready_chunk_text_trgm`（`gin_trgm_ops`，条件 `status='ready'`），并对 `core_material`、`core_knowledgeentry`、`core_knowledgechunk` 执行 `ANALYZE` |
| 改进提交 | `edb7b72`（后端导入的合并提交，迁移 0020 在其中，没有单独提交）；压测数据与原始 JSON 随 `6883d5d` 入库 |
| 归因 | 基线计划在 10016 个片段上对每行算 trigram 相似度，约 268.45 ms。只建索引时规划器因关联表统计过旧仍选 `entry_id` 索引，计划 384.235 ms、整组 `after20` 无收益（保留，不筛除）；三表 `ANALYZE` 后用上新索引，计划 0.674 ms。证据：`bench-plan-before.json`、`bench-plan-after.json`、`bench-plan-after-analyze.json` |
| 不变部分 | 查询语句、身份与课程/资料/片段 ready 约束、相似度阈值、排序均未改，固定数据的检索召回结果相同 |
| 代价 | 索引占 10272768 字节（约 9.8 MiB），写入有维护成本；迁移用 `AddIndexConcurrently` 且 `atomic=False`，中断可能留下 invalid index，需手工 `DROP INDEX CONCURRENTLY` 后重试 |

迁移前做过 `pg_dump`，在独立恢复库验证迁移通过、索引 `indisvalid=True`，课程与提交数据不变（`bench-integrity.json`：`index_valid=true`，`query_versions=20`，`load_versions=1280`，`chunks=10000`，正式成绩 0 份、AI 任务 0 项，旧提交 5.00/revision 4）。

## 方法与口径

| 项 | 内容 |
| --- | --- |
| 环境 | Docker Desktop Linux，20 个可见 CPU、8151900160 字节内存，Docker Server 28.1.1；同机 PostgreSQL 16/pgvector，Gunicorn 2 个 Uvicorn worker；现有 worker 和监控照常运行，不绕过认证和审计，不用数据库结果缓存 |
| k6 | 镜像 `grafana/k6:1.4.1`，digest `sha256:200d24a0770ad12761569993c723fd7d48b29fc7983ff5f976bf8b8dba4c7d21`；时间含 HTTP、JWT、业务和访问审计，不含浏览器绘制 |
| 负载 | 每个目标 20 VU、60 秒；基线与优化后各按 search → query → submit 串行执行；search/query 每轮思考 1 秒，submit 每轮 5 秒 |
| 账号 | 所有 VU 使用同一个学生账号，不是 20 个学生，写入会争用同一 Submission 行锁，不能外推多人提交上限 |
| 检索语料 | 固定随机种子 20261116 的 10000 段合成英文词法语料，SHA-256 `f60812cd33bf440cfc8eab1ab32142f4ba5f7b707a61d5823e2c2febe151c57d`；直接创建 ready 片段以隔离检索性能，不含真实课程文本，不测解析/Embedding 吞吐 |
| 提交场景 | 每轮一个独立键的新提交，再原样重放一次要求返回 200 且 `version_id` 一致；两次 HTTP 的延迟合并统计；提交不排队批改 |
| 阈值 | 失败率 < 1%，业务断言 > 99%；未事后降低。检索断言要求 `benchmarkneedle` 恰好命中一个片段，不以 HTTP 200 本身作为有效依据 |

结果文件：`before20-*.json`、`after20-*.json`、`afterstats20-*.json`（60 秒对照），`capacity{20,40,80}-*.json`（容量探测），各按 `search/query/submit` 三个目标；`bench-summary.json` 由 `python scripts/summarize_benchmark.py` 汇总，不筛除失败运行。原始 JSON 不含 Authorization 头和 JWT。`bench-integrity.json` 是压测后对数据库状态的核对结果（上节）。

## 全部运行

| 运行 | 目标 | VU | 请求数 | req/s | P95 ms | 错误率 |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| before20 | query | 20 | 1178 | 19.37 | 61.26 | 0.00% |
| before20 | search | 20 | 869 | 14.23 | 525.29 | 0.00% |
| before20 | submit | 20 | 480 | 7.81 | 154.75 | 0.00% |
| after20 | query | 20 | 1178 | 19.41 | 68.55 | 0.00% |
| after20 | search | 20 | 864 | 14.15 | 542.60 | 0.00% |
| after20 | submit | 20 | 480 | 7.78 | 154.67 | 0.00% |
| afterstats20 | query | 20 | 1173 | 19.30 | 77.04 | 0.00% |
| afterstats20 | search | 20 | 1160 | 19.34 | 51.15 | 0.00% |
| afterstats20 | submit | 20 | 480 | 7.80 | 134.71 | 0.00% |
| capacity20 | query | 20 | 2416 | 120.88 | 222.16 | 0.00% |
| capacity20 | search | 20 | 2825 | 141.33 | 228.66 | 0.00% |
| capacity20 | submit | 20 | 160 | 7.65 | 203.69 | 0.00% |
| capacity40 | query | 40 | 2316 | 115.12 | 460.72 | 0.00% |
| capacity40 | search | 40 | 2605 | 130.07 | 375.25 | 0.00% |
| capacity40 | submit | 40 | 320 | 14.63 | 464.97 | 0.00% |
| capacity80 | query | 80 | 2469 | 122.34 | 844.00 | 0.00% |
| capacity80 | search | 80 | 2650 | 130.01 | 743.30 | 0.00% |
| capacity80 | submit | 80 | 640 | 26.71 | 776.61 | 0.00% |

18 项运行 HTTP 错误为 0，业务断言失败为 0，阈值通过。容量探测中 search/query 无思考时间、20 秒；search 吞吐 141.33 → 130.07 → 130.01 req/s，query 120.88 → 115.12 → 122.34 req/s，从 20 VU 起已平台，80 VU 主要增加排队。submit 保持 5 秒思考，每轮新建加重放共 2 次 HTTP，没有找到饱和点；26.71 HTTP req/s 不等于每秒 26.71 份新提交。压测后一次瞬时资源采样：backend CPU 33.06%、内存 688.5 MiB，db CPU 303.35%、内存 204 MiB，只是单个时刻。

## 复现

### 夹具

用后端命令创建一个新的保留课程（含 10000 段语料、20 个固定历史版本的查询作业和一个提交作业），需要库里已有一名教师和一名学生账号：

```sh
docker compose exec -T backend python manage.py prepare_benchmark --teacher <教师邮箱> --student <学生邮箱> --output /tmp/benchmark-private.json
```

输出的私有 JSON 在容器内，用 `docker compose cp backend:/tmp/benchmark-private.json <私有目录>/` 取出。它含短期 JWT（8 小时失效），放在仓库外，不提交、不打印。

### 运行

```sh
docker run --rm --network campusclaw-team_default -v "$PWD/scripts:/scripts:ro" -v '<私有目录>:/private:ro' -v "$PWD/reports:/results" -e FIXTURE=/private/benchmark-private.json -e RUN_ID=before20 -e TARGET=search -e VUS=20 -e DURATION=60s -e THINK_SECONDS=1 grafana/k6:1.4.1 run /scripts/benchmark.js
```

query 同参数；submit 改 `TARGET=submit`、`THINK_SECONDS=5`。每次复现必须换 `RUN_ID`，否则已存在的幂等键会让新提交变成重放。正式库已有索引时不能当无索引基线，应在隔离恢复库里复现，不要临时删主库索引。

### 脚本与数据的对应关系

| 项 | 状态 |
| --- | --- |
| 2026-11-16 数据所用脚本 | `edb7b72` 的 `scripts/benchmark.js`，SHA-256 `601afc11511e93b42f65e6b2740d7b39398a84eaf5aa78095e09651aae4aad79`，提交接口期望 201 和 `id`（同步保存版本） |
| 当前脚本 | `b3939f3` 起期望 202 和 `task_id`（异步受理），SHA-256 `7501eea4c9f3ffaceff85b44048e743961532999c621b3de745a12886eb3048f` |
| 影响 | 用当前脚本跑 submit 测的是"写入提交并创建 pending 任务"的受理路径，与上表 201 流程的数据不可直接比较；search、query 两个目标的脚本逻辑没变 |
| `bench-summary.json` | `script_sha256` 仍是 `601afc11…`。重跑 `summarize_benchmark.py` 会把它改成当前哈希，所以没有重跑 |
| 夹具命令 | `prepare_benchmark` 里的作业描述仍写"真实 201 提交"，与现行 202 不符，只影响描述文字 |
| 已做 | 2026-12-08 用当前脚本重测 submit，作为 202 流程的新基线，见上一节「202 受理流程的提交压测」；之前的 201 数据保留作历史 |

## 202 受理流程的提交压测（2026-12-08）

用当前 `scripts/benchmark.js`（提交返回 202 与 `task_id`）对提交目标重测，同一脚本、20 VU、60 秒、思考时间 5 秒；新建专用压测账号和课程（`prepare_benchmark`，10000 段语料）。分两组：`coursework-worker` 运行、`coursework-worker` 停止。与上面 201 同步流程的数据不可直接比较。

| 组 | 提交 P95 | 平均 | 请求数 | 吞吐 | HTTP 错误 | 业务断言 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| worker 运行 | 223.1 ms | 86.0 ms | 480（新提交 240、同键重放 240） | 7.66 req/s | 0% | 100% |
| worker 停止 | 365.8 ms | 123.4 ms | 480（新提交 240、同键重放 240） | 7.51 req/s | 0% | 100% |

结论：受理接口的耗时不依赖后台消费，worker 停止时照样返回 202，P95 没有因为任务无人处理而升高到不可用；两组差异（运行组反而更低）在单次测量的噪声范围内，不能解读为"停 worker 更慢"。没有做"AI 批改草稿积压 100 条"的一组，只比较了 worker 运行与停止。原始数据：[worker 运行](bench-submit-202-worker-on.json)、[worker 停止](bench-submit-202-worker-off.json)。命令：

```sh
docker run --rm --network campusclaw-team_default -v "$PWD/scripts:/scripts:ro" -v '<私有目录>:/private:ro' -v "$PWD/reports:/results" \
  -e FIXTURE=/private/benchmark-private.json -e RUN_ID=<新 ID> -e TARGET=submit -e VUS=20 -e DURATION=60s -e THINK_SECONDS=5 \
  grafana/k6:latest run /scripts/benchmark.js
```

## 已知限制

- 同机单次测量，没有置信区间。基线开头同时跑过独立恢复库的建索引验证，可能造成短时资源争用；表、缓存状态和监控扫描无法完全恒定，不能把全部 HTTP 差值严格归因于一个索引。执行计划直接证明了访问路径变化。
- 单个作业保留 1280 个版本会增大原有全历史接口的负担，该接口的大历史分页不在固定 20 版本的查询测量内，不能据此说任意历史长度达标。
- 最终响应时间目标、可接受的队列积压和多人容量尚无团队共识的数值。
- 正式容量应在独占、固定 CPU/内存的机器上多轮重复。
