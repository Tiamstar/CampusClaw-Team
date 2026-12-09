# 安全反例用例（SQL / XSS / CSRF）

`cases/security-negative.json` 是 SQL、XSS、CSRF 反例的固定输入和期望，给 `verify_security_negative` 命令读取。命令向本机运行的 backend 发真实 HTTP 请求，所以需要活服务和两个现有账号，不在 `make check` 里执行。

## 文件结构

| 键 | 内容 |
| --- | --- |
| `schema_version` | 固定为 1，命令不认识其他版本 |
| `sql` | 4 条查询输入（`SQL-01` 至 `SQL-04`，含 `%_` 通配符样式） |
| `xss` | 1 条含 script、事件属性、`javascript:` 链接的帖子正文（`XSS-01`） |
| `csrf` | 7 个检查编号，按顺序对应命令里的 7 项检查：后台缺令牌、令牌错误、外站 Origin、有效对照，以及 API 匿名、仅 cookie 带 JWT、显式 Bearer |
| `specs` | 以上 12 个编号各自的前置条件、操作、期望，命令不读取这一项 |

## 什么会自动检查

| 检查 | 位置 | 是否在 `make check` |
| --- | --- | --- |
| JSON 可解析、三类反例齐全、每条有前置条件/操作/期望 | `scripts/tests/test_security_cases.py` | 是（`scripts/check.py` 先跑 `scripts/tests` 下的单元测试） |
| SQL 反例不扩大查询范围，字面值才匹配 | `backend/core/test_baseline_security.py` 的 `test_sql_injection_in_search_does_not_expand_scope`、`test_nonempty_forum_sql_queries_match_only_literal_values` | 是 |
| 后台 CSRF：缺令牌、错误令牌、外站 Origin 为 403，有效对照为 200 | 同文件 `test_admin_login_requires_csrf`、`test_admin_csrf_valid_invalid_and_foreign_origin_controls` | 是 |
| 仅 cookie 里的 JWT 不能授权 API 写入 | 同文件 `test_cookie_jwt_cannot_authorize_api_writes` | 是 |
| XSS：脚本、事件属性、`javascript:` 链接被渲染器清除 | `frontend/tests/mathMarkdown.test.ts`、`frontend/tests/htmlArtifacts.test.ts` | 是（`npm test`） |
| 用本文件的 JSON 对活服务发真实 HTTP 请求 | `manage.py verify_security_negative` | 否，手动运行 |

## 手动运行

前置条件：`.env` 已生成；`docker compose up -d` 后 `backend` 健康（`/health/` 返回 200）；库里已有一名可建课的教师和一名学生账号，且获得使用授权；命令只接受 loopback 的 HTTP 地址，密钥不通过命令参数传递。每次运行会新建并保留一个课程、7 个帖子和两个成员，不删除。

```sh
docker compose build backend && docker compose up -d --no-deps backend
docker compose cp apitest/cases/security-negative.json backend:/tmp/security-negative.json
docker compose exec -T backend python manage.py verify_security_negative --retain-fixtures --teacher <教师邮箱> --student <学生邮箱> --cases /tmp/security-negative.json
echo exit=$?
docker compose cp backend:/tmp/security-negative-evidence.json reports/security-negative-evidence.json
```

预期输出为一行一项的 `<检查编号>: True`，共 18 项（普通查询对照 1、SQL 空结果与字面值 8、XSS 原文存储 1、CSRF 7、成绩未变 1），`exit=0`。命令用服务器签发的 JWT，不是密码登录，也不测认证限流。

HTTP 通过只证明正文被原样存储。XSS 渲染还要在浏览器里看：教师打开输出课程的答疑论坛，帖子「安全反例：脚本与公式（保留记录）」，确认 DOM 里没有可执行的 script、事件属性或 `javascript:` 链接，`body` 上没有 `data-security-probe`。不要点击危险链接。

## 已知限制

- 真实 HTTP 与浏览器核对只在 [reports/security-negative.md](../reports/security-negative.md) 记录的那一次由实现者执行，另一名成员的独立复验尚无。
- 只覆盖论坛搜索和发帖入口、后台登录和一个 API 写入入口，不含更多编码变体。
