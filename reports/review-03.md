# 审核记录 03：演示审计缺口（登录操作者与后台请求号）

课程演示要求按请求号回查审计。2026-12-06 在主干 `17cc8a5` 上预演，发现两处缺口：成功登录的审计操作者为空；后台完成事件使用独立请求号且耗时为默认值 0。原始现象保留在 [demo-rehearsal-20261206-evidence.json](demo-rehearsal-20261206-evidence.json)，预演过程见 [demo-rehearsal-20261206.md](demo-rehearsal-20261206.md)。规约依据 [SEC-003 关键操作审计与隐私](../openspec/changes/establish-course-foundation/specs/delivery-security/spec.md) 与 [FND-004 作业批改与错题闭环](../openspec/changes/establish-course-foundation/specs/course-core/spec.md)。

| 项 | 内容 |
| --- | --- |
| 审核日期 | 2026-12-06 |
| 手段来源 | 脚本（预演时 39 个 HTTP 请求发现缺口，修复后 40 个 HTTP 请求复测）+ AI 自审（七类）+ 后端回归 |
| 修复提交 | `ab21097`，经 PR #5 由合并提交 `0c796f9`（陈志康，"审核通过"）合入 |
| 新增用例 | `backend/core/tests.py::WorkflowTests.test_login_audit_identifies_only_successfully_authenticated_actor`；`test_homework.py` 增加受理请求号与耗时的断言 |
| 迁移 | `0034_submission_processing_request_id`：给提交版本加一个受理请求号字段 |

## 审核条目

| 手段 | 查了什么 | 判据 | 结果 |
| --- | --- | --- | --- |
| 脚本 | 预演：登录 200 之后的审计行 | `actor_id` 为该学生 | 缺陷：成功登录的 HTTP 审计操作者为空。修复后为认证账号 ID；匿名密码错误为 400，操作者仍为空 |
| 脚本 | 预演：提交受理与后台完成事件 | 同一次提交的受理事件与完成事件共享请求号，完成事件耗时为实际处理时间 | 缺陷：两者请求号不同，完成事件耗时为 0。修复后共享请求号 `9bf69ac1a00b4dde8267cc318cd398bb`，分别记录 10 ms 与 1 ms（合成学生 #6，任务 #2） |
| AI 自审 | 业务与事务 | 新提交在原事务内保存服务端受理请求号；同键重放返回原任务，原请求号随任务保留；只有有效认领实际写入终态后才记录完成事件 | 通过 |
| AI 自审 | 数据库与兼容 | 0034 只加字段；历史版本保留，旧任务没有原号时沿用独立审计号 | 迁移漂移检查通过 |
| AI 自审 | 公共函数与错误处理 | 复用 HTTP 审计与 worker 审计入口，不新增第二套 | 通过 |
| AI 自审 | 安全与隐私 | 只存账号、任务、请求号与耗时；学生任务响应无受理请求号字段；审计无邮箱、密码、令牌、作答和模型正文 | 通过 |
| AI 自审 | 性能 | 无额外登录查询；用单调时钟记录处理耗时 | 通过 |
| 脚本 | 后端定向回归（29 项，下方命令） | 退出码 0 | 通过；另有 40 个 HTTP 请求的隔离复测通过，正式分数与发布时间仍为空 |

## 人工确认与交叉评审

- 人工确认补的用例或规则：无单独记录。登录审计用例和请求号断言由 `ab21097` 一并入库。
- 交叉评审：PR #5 由另一位成员合入，提交信息为"陈志康审核通过"。仓库内无书面评审意见。

## 已知限制

- 历史任务没有受理请求号，只能用任务 ID 和时间关联。
- 审计写入本身失败时仍按现有机制记录，不补写。

## 复跑

前置条件：`.env`、`db` 容器、`backend` 镜像。修复后的复查路径按 [演示复跑清单](../docs/demo.md) 操作，再按请求号回查审计。

```sh
docker compose run --rm --no-deps backend python manage.py test core.tests.WorkflowTests.test_login_audit_identifies_only_successfully_authenticated_actor core.test_homework core.test_baseline_security core.test_security_math --noinput
echo exit=$?
```

预期：`OK`，`exit=0`；记录采集时的数量为 29 项，之后其他提交又增加了用例，以命令实际输出为准。

## 状态

本机验证通过。另一名成员的独立复跑记录尚无。
