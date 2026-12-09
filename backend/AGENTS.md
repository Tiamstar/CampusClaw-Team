# 后端模块规则

写给修改 `backend/`（Django 5.2、DRF、PostgreSQL）的成员和 AI 工具。通用流程、门禁和证据规则见 [根 AGENTS.md](../AGENTS.md)，这里只写后端特有的约束。

## 分层与依赖方向

`core/urls.py` → `core/*_views.py`（解析请求、鉴权、组装响应）→ `core/*_service.py`（业务规则、事务）→ `core/*_models.py`（表与约束）。

- 依赖只能向右。service 不导入 views；models 不导入 service。
- 视图不写业务规则；规则放 service，便于被 worker 与管理命令复用。
- 新增路由同步更新 [docs/api.md](../docs/api.md)；新增模块同步写 `test_<模块>.py`。
- 一次性验证脚本放 `management/commands/verify_*.py` 并在 PR 中说明用途，不在视图中夹带调试入口。

## 权限与班级隔离

- 班级是隔离边界。所有按课程的列表和按 ID 访问都先解析课程，再用真实 `Membership`（课程、用户、角色）加 `user.is_active` 判定，不信任请求体里的角色或课程。
- 非课程成员按 ID 访问返回 404，响应体与不存在的资源完全相同；课程成员但角色不足返回 403。统一用 `core/errors.py` 的 `require_member`、`not_found`，不要自己拼 404 文案，也不要先 `get_object_or_404` 再判 403，避免泄露对象是否存在（回归见 `test_error_contract.py`）。
- 所有 `/api/` 错误体只有 `{"error": "固定中文"}`，不输出 `detail`、英文默认文案或内部模型名；新视图抛 DRF 异常即可，由 `core.errors.exception_handler` 转换。
- 新代码不要再复制成员查询的变体；现有 helper 是否检查 `is_active` 的差异见 [docs/security.md](../docs/security.md) 的已知限制。
- 工具与 MCP 执行时再次检查授权，不沿用生成提示词时的结果（`test_baseline_security.ToolReauthorizationTests`）。
- 被拒绝的请求也写审计（`RequestAuditMiddleware`），不要在视图里吞掉 401、403。

## 事务与外部调用

- 校验在写入之前完成；只读 GET 不产生业务写入，也不调用模型或外部网络。
- 事务内不调用模型、网络或其他慢操作：先落库一条 pending 任务，由 worker 执行。受理接口返回 202 与任务 ID。
- 幂等用数据库唯一约束（如 `unique_index_request`、`unique_submission_request`），不用“先查再写”。同键同内容返回原结果，同键不同内容返回 409。
- 并发状态转换用 `select_for_update` 或条件更新，并给出并行用例（参考 `test_quiz.QuizConcurrencyTests`、`test_index_tasks`）。
- 文件写入不在数据库事务内，异常时显式补偿删除已写文件。
- 超时或崩溃后无法确认副作用的调用不自动重放（MCP 一次性确认，5 分钟过期）。

## 迁移

- 改模型必须带迁移，`make check` 中的 `makemigrations --check --dry-run` 必须通过；迁移文件不手工改已合入的编号。
- 迁移前先备份；新增非空列要给默认值或分步迁移；写明回滚方式（回滚迁移编号或从备份恢复）。
- backend 容器启动时执行 `migrate`，多副本部署前需把迁移拆成单独步骤。

## 模型、技能与用量

- 常规检查使用 `MODEL_PROVIDER=mock`；真实模型验证用显式 `--real` 命令，结果单独标注。
- 未上报的 token 用量记为 `null`，不补 0；旧审计记录与未知领取时间不混用。
- 修改技能须保留来源和许可，用户上传的技能保持私有，旧绑定保持兼容；技能清单以 `core/teaching_skills/catalog.json` 为准。
- 提示词和审计中不写异常原文、失败的模型输出或凭据；失败只记固定分类。
- 题库导入保留逐行预览、全批校验、幂等重试、全有或全无写入。

## 测试与命令

- 每个行为变化对应一个失败路径用例；安全或一致性修复先写能复现旧问题的用例。
- 测试用 mock 模型，不依赖外网；并发用例用 `TransactionTestCase`。
- 冒烟脚本保留合成数据，写新的证据文件，不在 `finally` 中删库，不把密码放进命令参数。

```sh
docker compose run --rm --no-deps backend python manage.py test core.test_quiz --noinput   # 单个模块
docker compose run --rm --no-deps backend python manage.py makemigrations --check --dry-run
make check
```
