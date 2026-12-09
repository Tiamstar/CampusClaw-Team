# CampusClaw Team 工程规则

写给在本仓库工作的成员和 AI 工具：改代码、写规约、做评审前必读，规则随 PR 评审，与生产代码同级对待。模块级规则见 [backend/AGENTS.md](backend/AGENTS.md) 与 [frontend/AGENTS.md](frontend/AGENTS.md)，冲突时以更近的文件为准。项目现状和证据不写在这里，见 [reports/README.md](reports/README.md)。

## 1. 读取顺序

1. 任务点名的 `openspec/changes/<change>/`（proposal、design、tasks、specs），以及 `openspec/specs/` 中已归档的长期规约（索引见 [openspec/specs/README.md](openspec/specs/README.md)，change 原件在 `openspec/changes/archive/`）。写规约的格式规则见 [openspec/config.yaml](openspec/config.yaml) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。
2. 要改的目录下的 AGENTS.md。
3. [docs/architecture.md](docs/architecture.md)（权限矩阵、状态机、评分公式）与 [docs/api.md](docs/api.md)（路由）。
4. [docs/README.md](docs/README.md) 查其他文档，不要凭印象猜配置和命令。

## 2. 规约先行流程

准入顺序固定，任何一步缺失都不得进入下一步：

| 步骤 | 做什么 | 留下什么 |
| --- | --- | --- |
| 1 读规约 | 读关联 Requirement 与 Scenario，列出受影响的正常、失败、边界路径 | PR 描述中的 Requirement ID |
| 2 AI 初稿 | 按规约实现并写测试；行为变化同步文档 | 提交 |
| 3 AI 自审 | 按第 4 节七类核查表逐类提问，写自审记录 | `reports/review-*.md` |
| 4 脚本门禁 | `make check`、`make check-security`，取退出码 | 命令与退出码 |
| 5 人工确认 | 作者逐条核对自审结论，补一条用例或一条规则 | 新用例或本文件的改动 |
| 6 交叉评审 | 另一名成员评审 PR，不得自己合入自己的 PR | PR 评审记录 |
| 7 合入 | 评审通过后合入 main，再勾选 `tasks.md` | `tasks.md` 的 `evidence:` |

`tasks.md` 的复选框只在对应 `verify:` 命令跑过、`evidence:` 能指到测试或报告后勾选。

新工作仍从 `openspec/changes/<change>/` 开始；验收完成后按 [openspec/specs/README.md](openspec/specs/README.md) 的步骤归档，规约并入 `openspec/specs/<capability>/spec.md`，change 原件移到 `openspec/changes/archive/<日期>-<change>/`。已归档的 Requirement 需要改动时，新建 change 用 MODIFIED 条目提出，不直接改 `openspec/specs/` 下的文件。

## 3. 合入门禁与红线

- 红线：未经上述步骤 3 至 6 的 AI 生成代码不得合入 main，也不得上线。不直接 push main，不 force push。
- 门禁命令：`make check`（迁移漂移、后端回归、前端测试与构建）与 `make check-security`（密钥扫描、依赖审计）退出码均为 0；`openspec validate --all --strict` 通过。
- 先红后绿：修复缺陷或补门禁时，先在改动前的代码上跑出失败（记录改坏位置与红屏退出码），再给出修复提交号和绿屏退出码 0，写入 [reports/gate-red-green.md](reports/gate-red-green.md)。
- 安全或数据一致性修复必须带一个能复现旧问题的回归用例。
- CI 配置在 `.github/workflows/baseline.yml`；main 分支保护已由仓库所有者启用（规则项未入库），状态见 [reports/pipeline.md](reports/pipeline.md)。

## 4. 七类核查表

AI 自审、脚本、人工确认三类手段分别登记。核查按四步拆解：对照规约确认改了什么；按下表逐类提问；跑脚本取退出码；人工确认并补一条用例或规则。

| 类别 | 核查问题 | 手段 | 仓库内检查位置 |
| --- | --- | --- | --- |
| 接口入口 | 传进来的参数都检查了吗？除了“登录了没有”，有没有检查这份数据属于当前用户？返回的内容里有没有多余字段？（本仓库补充：非法输入、未登录、越权、对象不存在分别返回 400、401、403、404；GET 无写入和外部调用） | 脚本为主，AI 自审补读 | `backend/core/test_baseline_security.py`、`test_platform.py`、`test_homework.py`；路由表 `docs/api.md` |
| 业务逻辑 | 和需求文档、验收场景一条条对过吗？状态是怎么流转的，有没有漏掉中间状态？有没有违反本组定的规范？（对照关联 Requirement 的 Scenario，含失败路径） | AI 自审（对照规约），人工确认 | `openspec/changes/<change>/specs/`、`tasks.md` 的 `verify:`；对应 `backend/core/test_<模块>.py`、`frontend/tests/` |
| 数据库 | 需要连续写多处的地方，是不是放在同一个事务里？唯一性是用数据库约束保证的，还是靠“先查一遍”？（本仓库补充：迁移与模型一致；事务内不调用模型或网络；查询走索引） | 脚本（迁移漂移），人工（索引与执行计划） | `scripts/check.py` 的 `makemigrations --check`；`backend/core/migrations/`；`test_index_tasks.py` 的回滚用例；`reports/bench.md` |
| 公共函数 | 是不是把同一段逻辑复制到了多个文件？出错时是悄悄吞掉，还是明确地报出来？（本仓库补充：边界值与旧数据兼容） | AI 自审（查重复），脚本（单测） | `backend/core/*_service.py` 与对应 `test_*.py`；`frontend/src/*.ts` 与 `frontend/tests/` |
| 错误处理 | 每种失败情况都有出口吗？报错信息有没有把内部结构、路径、配置这些细节暴露出去？（本仓库补充：失败留状态和审计；超时、重复投递、未知副作用不自动重放） | 脚本（故障注入用例），AI 自审 | `test_scheduled_tasks.py`、`test_index_tasks.py`、`test_tool_confirmation.py`；`frontend/tests/apiError.test.ts` |
| 安全与隐私 | 敏感字段有没有脱敏？用户输入有没有先校验再使用？返回给用户的内容有没有先转义？（本仓库补充：班级隔离在列表和按 ID 访问中都校验；SQL、XSS、CSRF 反例；工具执行再次授权） | 脚本（gitleaks、pip-audit、npm audit、反例用例），人工（权限设计） | `make check-security`；`test_baseline_security.py`；`apitest/cases/`；`docs/security.md` |
| 性能 | 有没有在循环里逐条查数据库？查询条件有没有用到索引？列表接口有没有分页？（本仓库补充：受理接口 P95 不随处理耗时增长） | 脚本（k6），人工（执行计划） | `scripts/benchmark.js`；`reports/bench.md` |

手段的选择依据：能写成断言的交给脚本；需要对照规约文字或判断设计取舍的由 AI 先自审、人工再确认；自审结论没有人工确认就不算通过。

## 5. 高风险三查

并发、事务、权限的改动合入前，重跑对应记录里的命令，并在 PR 中贴出退出码。

| 主题 | 记录与可复跑命令 |
| --- | --- |
| 并发（重复开考、并行交卷、重复认领） | [reports/risk-concurrency.md](reports/risk-concurrency.md) |
| 事务（上传回滚、重建失败保留旧索引） | [reports/risk-transaction.md](reports/risk-transaction.md) |
| 权限（同班、外班、撤权后的工具执行） | [reports/risk-authz.md](reports/risk-authz.md) |

## 6. 证据诚实规则

- 自测、脚本结果、队友独立验收是三种证据，登记时分开写；只有成员陈述、没有原始记录的，写明“无原始记录”，不当作脚本证据。
- 没跑的命令写“未执行”；跑过的写命令、日期、提交号和退出码。
- 模型输出先由人工核对再引用；模型“成功生成”只证明格式，裁图和语义是否正确另行检查。
- mock 与真实模型的结果分开标注；常规检查使用 mock，真实模型验证用显式 `--real`。
- 合成账号、合成数据、模拟照片标注为合成，不当作真人或实拍样本。
- 未上报的用量记为未知，不补 0；演示调用不计入真实服务证据。
- 性能数据写明测试规模（VU 数、时长、账号数），单账号结果不外推为多人容量。
- 注入失败的结果只说明失败控制生效，不说明模型能抵抗注入；存储原文与页面渲染结论分别验证。
- 未完成的项目（如 CI 上由缺陷触发的红色运行）写明缺什么、谁来做，不勾选、不写“通过”。
- 修复前的失败记录和复测记录都保留，不合并成一条。

## 7. 数据与密钥

- 密钥只从环境变量加载。`.env`、令牌、真实答卷、带身份的成绩、生产日志、数据库备份不进仓库；示例配置只放占位符。
- 日志只记身份 ID、资源 ID、动作、结果、耗时和请求号；提示词与审计中不写异常原文、失败的模型输出或凭据。
- 夹具密码只经环境变量安全输入，不写进命令参数。`seed_acceptance` 只用于空库，不在已有教学数据的库上导入、覆盖或重置；保留的验收账号和课程不删除。
- 备份写到仓库外的新私有目录，不覆盖源库和源卷。自定义 Compose 必须显式指定项目名，并先核对 db 和 backend 身份。
- 生产 HTTPS 演练使用新项目、新卷和合成数据，不发布宿主端口；可信代理头只在 backend 不对外发布的拓扑启用。
- 构建使用锁文件；配置缺失时启动失败；数据库不可用时就绪检查返回 503；迁移前先备份。

## 8. AI 工具与模型版本

- Harness：Codex、Claude Code，用于实现、自审和写测试。新增工具或更换模型，先在本节登记并经 PR 评审。
- 模型版本：以提交说明和 PR 描述为准，待补；仓库内目前没有逐次记录。PR 模板要求写明工具、模型、生成范围和自审手段。
- 关键变更的提示词、模型版本和上下文写进 PR 描述，不做黑盒合并。

## 9. 出错改规则，不改对话

AI 重复犯同一类错误时，不在对话里反复纠正：在最近一级的 AGENTS.md 加一条可检查的规则（写“应当怎样”，附一个文件或测试位置），随 PR 评审合入，再让新会话重做。能被脚本检查的规则同时补一个用例。

## 10. 常用命令

| 目的 | 命令 |
| --- | --- |
| 启动全部服务 | `make up`（停止：`make down`） |
| 门禁前置（.env、db、backend 镜像） | `make prepare` |
| 功能门禁 | `make check` |
| 安全门禁（需 gitleaks 8.30.1、pip-audit 2.10.1） | `make check-security` |
| 高风险三查（并发、事务、权限，共 6 项） | `make risk` |
| 公网隧道（启动/停止） | `make tunnel` / `make tunnel-stop` |
| 生成带原始输出的复跑记录 | `python3 scripts/record_rerun.py --who "<姓名>"` |
| 规约校验 | `npx --yes --package=@fission-ai/openspec@1.15.0 openspec validate --all --strict --no-interactive` |
| 单个后端模块 | `docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput` |
| 前端测试与构建 | `cd frontend && npm test && npm run build` |
| 冒烟（mock，保留合成数据） | `python scripts/smoke.py --sandbox --retain-fixtures --output reports/smoke-new-run.local.json` |
