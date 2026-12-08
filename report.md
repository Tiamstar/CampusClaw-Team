# CampusClaw 项目报告

- 仓库：[CampusClaw-Team](https://github.com/Tiamstar/CampusClaw-Team)。本报告使用 `17cc8a5` 与 `0c796f9` 的运行证据。后续主干 `438c993` 合入了报告修订，运行代码与 `0c796f9` 一致。
- 演示视频下载地址：https://disk.pku.edu.cn/link/AAC07A9B88CF6D41B481D6334D3B750F1C
文件名：演示录屏-3分钟.mp4
有效期限：2027-01-08 01:40。
- 分工：陈志康负责[项目基座](docs/baseline-v0.1.0.md)与集成验收。李非凡负责随机组卷及定时任务修复（`4dcd605`）、作业异步受理（`b3939f3`）与演示审计串联（`ab21097`），分别由 PR #2、#4、#5 合入。
- Harness：Codex、Claude Code，按 [AGENTS.md](AGENTS.md) 读取规约、生成改动、自审和执行验证。

## 1. 一句话介绍

CampusClaw 帮助高校课程教师处理作业批改和答疑，学生可查询作业处理进度，教师复核后发布正式成绩。

## 2. AI 写了什么

代码和规约由 Codex 辅助生成与迭代。其他产出包括[仓库规则](AGENTS.md)、[接口反例](apitest/README.md)、[后端回归](backend/core/test_homework.py)和[前端回归](frontend/tests/homework.test.ts)、评审与三查记录（第 3、4 节）、[压测脚本](scripts/benchmark.js)和[结果](reports/bench.md)、[检查命令编排](Makefile)及[演示复跑说明](docs/demo-rehearsal.md)。

| 七类核查 | 手段与判据 |
| --- | --- |
| 接口入口 | 接口测试断言非法输入 400、未登录 401、跨班讲义 404。 |
| 业务逻辑 | 对照 OpenSpec，回归验证提交 202、状态可查、教师复核后才公开正式成绩。 |
| 数据库 | 检查迁移漂移，故障注入验证回滚，用查询计划对照索引收益。 |
| 公共函数 | 回归覆盖分值边界、非法输入及旧规则兼容。覆盖率阈值待补。 |
| 错误处理 | 注入扫描异常与重复投递，验证其余扫描继续、同键返回原任务。 |
| 安全 | 执行依赖审计、密钥扫描及权限反例。 |
| 性能 | k6 固定 20 VU、60 秒比较 P95、吞吐和错误率。团队性能阈值待定。 |

## 3. 审核记录

| 记录与手段 | 对象、判据与结果 |
| --- | --- |
| [定时任务隔离](reports/review-scheduled-task-isolation.md) · AI 自审、回归 | 论坛扫描异常后仍应调用自动交卷。旧版调用 0 次，修复后同一组回归通过。 |
| [随机组卷](reports/review-random-bank-quiz.md) · AI 自审、回归 | 无题库分值的题应可按知识点抽取，规则分值应冻结。HTTP 预演得分 7.50，题库原分值仍为空。 |
| [演示审计](reports/review-demo-audit-20261206.md) · HTTP 脚本、回归 | 登录应记录操作者，提交受理和后台完成应共享请求 ID。预演发现缺口，修复后 40 个 HTTP 请求符合预期，操作者、请求号和耗时可回查。 |

## 4. 高风险三查

- **并发**：PostgreSQL 并发回归断言重复开考共用答卷、并行交卷只写一个评分版本、索引任务只被领取一次。两项通过。[记录与命令](reports/risk-concurrency.md)
- **事务**：故障注入断言资料入队失败后回滚记录和文件，索引重建失败后保留旧片段。两项通过。[记录与命令](reports/risk-transaction.md)
- **权限**：JWT 接口和撤权回归断言任课教师查任务 200、同班学生 403、外班身份 404，撤权后工具执行被拒。两项通过。[记录与命令](reports/risk-authz.md)

## 5. 门禁与演示

- **验证命令**：`make check`、`make check-security`。主干 `17cc8a5` 统一检查退出 0，宿主脚本 20 项、后端 290 项、前端 165 项通过。`0c796f9` 上 Compose 健康，迁移 0033/0034 已应用，作业、调度和索引 25 项定向回归通过；该提交全量检查、远端 CI 和主干必过规则待复核。[预演记录](reports/demo-rehearsal-20261206.md) · [流水线](reports/pipeline.md)
- **先红后绿**：同一自动交卷回归在旧实现上退出 1，在修复版上退出 0。复跑命令见[演示复跑清单](docs/demo-rehearsal.md#3-复跑高风险三查与门禁)。
- **录屏待交**：三分钟内展示真实验证命令与结果，再用手机演示登录 200、提交 202 与任务 ID、轮询成功、跨班讲义 404，并回查审计。HTTP 预演采到 pending 和 succeeded，running 由回归覆盖。实际手机验收、队友独立复跑及三名真实使用者反馈待记录。[录屏脚本](docs/demo-recording-script.md) · [反馈模板](docs/templates/user-feedback.md)

## 6. 复盘

图文测验评阅曾把正确选项 C 的索引 2 解释成 B 或数值，给出 0/3 的评分建议。返工涉及修改输入契约、追加回归、用同一答卷复测并核对正式分数状态。修复版显式提供索引、字母标签和选项正文。实际返工人时未统计。[前后对照](reports/review-batch-quiz-review.md)
