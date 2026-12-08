# 审核记录 04：学生作业异步受理

学生提交作业改为先返回 202 和任务 ID，再由 `coursework-worker` 异步核对作答与附件，状态可查询。对应课程第 8 课异步三判据和第 10 课四步演示，规约依据 [FND-004 作业批改与错题闭环](../openspec/changes/establish-course-foundation/specs/course-core/spec.md)。该任务只核对作答和附件可用，不做文档解析、模型评分或考试判分；批改草稿、复核与发布仍由教师独立发起。

| 项 | 内容 |
| --- | --- |
| 审核日期 | 2026-12-06 |
| 手段来源 | AI 自审（七类）+ 脚本（后端、前端回归，HTTP 冒烟，依赖审计） |
| 实现与修复提交 | `b3939f3`，经 PR #4 由合并提交 `17cc8a5`（陈志康，"审核通过"）合入 |
| 新增用例 | `backend/core/test_homework.py::test_submission_task_lifecycle_is_private_and_does_not_grade`、`::test_missing_upload_fails_processing_without_dropping_version`；`frontend/tests/homework.test.ts` 的 `polls the accepted homework task until completion and stops on a terminal result` |
| 迁移 | `0033_submission_processing`：保留原行和成绩，旧行无任务状态 |

## 审核条目

| 手段 | 查了什么 | 判据 | 结果 |
| --- | --- | --- | --- |
| AI 自审 | 接口入口 | 合法首次提交返回 202 和 `task_id`，原版本字段仍在；`GET /api/submission-tasks/{id}/` 按当前课程成员和提交所有权查询 | 通过 |
| AI 自审 | 业务逻辑 | 任务成功仅表示作答与附件可用；教师可继续独立发起 AI 草稿、复核与发布 | 通过 |
| AI 自审 | 数据库与并发 | 提交、附件关系和 pending 在同一事务保存；条件更新认领并绑定开始时间；过期重新领取后旧执行不能写回 | 通过（0033 保留原行与成绩） |
| AI 自审 | 公共函数 | 复用提交版本、幂等键、文件存储、角色校验、审计和现有作业 worker | 通过 |
| AI 自审 | 错误处理 | 缺失附件记录失败并保留作答；状态查询短暂失败时学生端提示并继续轮询 | 通过：`test_missing_upload_fails_processing_without_dropping_version` |
| AI 自审 | 隐私 | 任务端点只返回标识、状态和时间；非本人成员和跨班账号得 404 | 通过：`test_submission_task_lifecycle_is_private_and_does_not_grade` |
| AI 自审 | 性能 | 每次扫描最多 20 条任务，批量加载附件元数据；读存储状态放在写事务之外 | 通过；容量目标未定 |
| 脚本 | 隔离 PostgreSQL 迁移漂移检查 | 无漂移 | 通过 |
| 脚本 | 全量门禁（采集时） | 后端 290 项、宿主脚本 20 项、OpenSpec 9 项通过 | 通过；数字为当时快照，现状见 [report.md](../report.md) |
| 脚本 | 真实 HTTP 冒烟 | 39 个请求符合预期，两个合成班级及账号保留 | 通过；实际轮询采到 pending 和 succeeded，running 由后台单元回归在处理过程中通过 GET 观察 |
| 脚本 | 前端全量与生产构建（Node 22 容器） | 165 项通过 | 通过 |
| 脚本 | 依赖审计 | 高危与严重为 0 | 发现 DOMPurify 高危通告，升至 3.5.1 后复跑为 0，剩余 2 低危、3 中危 |

## 人工确认与交叉评审

- 人工确认补的用例或规则：无单独记录。后端两个用例和前端轮询用例由 `b3939f3` 一并入库。
- 交叉评审：PR #4 由另一位成员合入，提交信息为"陈志康审核通过"。仓库内无书面评审意见。

## 复跑

前置条件：`.env`、`db` 容器、`backend` 镜像；冒烟另需 `docker compose up -d` 全部服务就绪。先升级到 0033 并启动 `coursework-worker`。

```sh
docker compose run --rm --no-deps backend python manage.py test core.test_homework core.tests.WorkflowTests --noinput
echo exit=$?
python3 scripts/check.py
echo exit=$?
python3 scripts/smoke.py --sandbox --retain-fixtures --output reports/async-submission-fresh.local.json
echo exit=$?
```

人工路径见 [演示复跑清单](../docs/demo.md)：同键重放应得同一任务；同班其他学生和外班账号查任务得 404；同班讲义 200、跨班讲义 404；任务成功后学生端仍需等教师发布正式成绩。

## 状态

本机自测通过。另一名成员的独立复跑和正式手机录屏尚无。采集时宿主统一检查入口曾因 PATH 缺 npm 停止，当时功能检查按组件分别执行。
