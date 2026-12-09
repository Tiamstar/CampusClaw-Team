# 公网访问：Cloudflare 隧道

2026-12-08，本机运行的整套服务通过 Cloudflare Quick Tunnel 暴露到公网，任何人用下面的地址都能访问；四步演示已经从公网地址走通。

| 项 | 内容 |
| --- | --- |
| 公网地址 | `https://davidson-frontpage-freely-python.trycloudflare.com`（2026-12-09 重新部署，以 `make tunnel` 的输出为准；2026-12-08 的地址 `blake-pipes-medicaid-phi.trycloudflare.com` 已失效） |
| 方式 | 本机 `make up` 启动 11 个容器，`cloudflared` 把 `http://localhost:5174`（Nginx 前端，反代后端）映射到 `*.trycloudflare.com`，Cloudflare 终止 HTTPS |
| 版本与校验 | cloudflared 2026.12.0，二进制 SHA-256 `55a73f40dfac9bee4a3bde83d8e8ff9364ba35816c4921adca949dc4fb9ba3ef`，与官方发布页公布值一致 |
| 模型 | mock（演示模式）；讲义索引使用本地哈希向量，不调用外部服务 |
| 账号 | 2026-12-09 起：教师 1 个、学生 1 个（均加入「演示课程A：量子计算导论」），合成账号；2026-12-08 的库有教师 1、A 班学生 1、B 班学生 1。凭据不入库，提交时单独提供 |

## 复现

```sh
make up                                   # 启动并等待健康检查通过
# .env 中 ALLOWED_HOSTS 需包含 .trycloudflare.com
make tunnel                               # 启动隧道并打印地址；make tunnel-stop 停止
curl -s https://<打印出的地址>/health/     # 期望 200
```

`scripts/tunnel.sh` 在申请隧道时不经 HTTP 代理，原因：经共享代理出口时 Cloudflare 返回 HTTP 429（本次实测）。

## 从公网地址走四步演示（2026-12-08 实测输出）

```text
public url https://blake-pipes-medicaid-phi.trycloudflare.com
1 login 200
search hybrid 200 [('讲义-quantum.md', 'hybrid')]
2 submit 202 pending
3 poll 200 succeeded
4 cross-class materials 404 {'error': '资源不存在或无权访问'}
  cross-class assignment 404 {'error': '资源不存在或无权访问'}
  nonexistent assignment 404 {'error': '资源不存在或无权访问'}
/admin/ via tunnel 404
/health/ 200 server= cloudflare
NUL search 400 {'error': '检索内容含有不支持的字符'}
student courses 200 ['演示课程A：量子计算导论']
```

- 外班访问与访问不存在的资源，状态码和响应体完全相同，无法探测资源是否存在。
- 经隧道访问 `/admin/` 返回 404：`frontend/nginx.conf` 对带 `Cf-Connecting-Ip` 头的请求拒绝管理后台。后台只能从本机 `http://localhost:5174/admin/` 访问。

复跑：`python3 scripts/verify_public.py --base https://<地址> --creds <账号文件>`（或 `make verify-public BASE=https://<地址> CREDS=<账号文件>`），账号文件放在仓库外；脚本逐步打印 ok 或 FAIL，任一步失败时退出码非 0。

## 2026-12-09 重新部署与账号

机器上重新构建并启动了整套服务，隧道地址随之改变。以下是这次实际执行的事项；没有重跑四步演示，也没有重跑 `scripts/verify_public.py`（新库没有 B 班学生、讲义和作业）。

| 项 | 内容 |
| --- | --- |
| 环境 | 宿主机的 Docker 桥接网络没有外网，镜像构建走 `network: host`，Python 依赖用清华 PyPI 镜像，前端依赖用 npmmirror；这些配置放在仓库外的临时 compose 覆盖文件里，没有入库 |
| 启动 | 11 个容器 healthy，本机 `/health/live/` 返回 200 |
| 隧道 | `make tunnel` 打印 `https://davidson-frontpage-freely-python.trycloudflare.com` |
| 账号创建 | 新库已完整启动过，`seed_acceptance` 按规则拒绝执行，所以走产品的验证码注册：验证码从本机 Mailpit 读取，教师的 `can_create_course` 在后端容器里置位（与兑换教师邀请码的效果相同），再由教师通过 `POST courses/` 建课，学生用课程码加入。邮箱不入库（原因见下文暴露面检查），姓名带“（合成）”，密码随机生成，写在仓库外的权限 600 文件里 |
| 公网实测 | 教师登录 200、课程列表 200（角色 teacher）；学生登录 200、课程列表 200（角色 student）；错误口令登录 400；`/health/` 200；`/` 200；`/admin/` 404 |

这是自测，没有队友独立验收。

## 限制

- 地址不固定：无账号的 Quick Tunnel 没有可用性保证，`cloudflared` 重启后地址会变，需要更新 [report.md](../report.md) 抬头和本文件。要固定地址需要在 Cloudflare 上有域名，改用命名隧道。
- 服务运行在本机，机器关机、断网或 `cloudflared` 退出时公网不可访问。
- 限流按来源 IP 统计：`frontend/nginx.conf` 把 `Cf-Connecting-Ip` 作为来源地址，访客各算各的。该头经隧道无法伪造（实测带该头的请求被 Cloudflare 以 403 拒绝）。限流按邮箱也计数，每个邮箱 15 分钟 10 次，知道账号邮箱的人可以短时间锁住该账号登录，见 [security.md](../docs/security.md) 的限流一节。
- 注册需要邮箱验证码，验证码发到本机 Mailpit，公网访客收不到，所以公网访客只能使用提供的演示账号。
- `sandbox-runner` 挂载 `docker.sock`（见 [security.md](../docs/security.md)），本机若被攻破风险较大；它不对公网开放，只被后端内部调用。
- 备选方案：`deploy/compose.production.yml` 和 `deploy/Caddyfile` 提供带域名的生产 HTTPS 部署，见 [docs/deployment.md](../docs/deployment.md)，本次没有使用。

## 暴露面检查（2026-12-08）

从公网地址探测，加上对仓库和本机监听端口的核对。

| 检查 | 结果 |
| --- | --- |
| 宿主监听端口 | 数据库 5434、后端 8001、MCP 8101、Mailpit 1026/8026、前端 5174 都只绑定 `127.0.0.1`；`sandbox-runner` 不发布端口。隧道只转发 5174 |
| 未登录访问 | `/api/courses/`、`/api/files/…/download/` 等返回 401；`/admin/` 返回 404；`/media/` 不直接提供，上传文件只能走带授权的下载接口 |
| 路径探测 | `/.env`、`/.git/config`、`/metrics` 等返回的是前端首页（单页应用兜底，396 字节），不是文件内容 |
| 公开接口 | 只有登录、验证码、`/health/`（返回 `{"status":"ok","database":"ok"}`）和静态资源；验证码发到本机 Mailpit，访客收不到，也无法借此注册 |
| 页面响应头 | 修复前页面没有 `X-Frame-Options`、`nosniff`；现在 `frontend/nginx.conf` 为页面加上这些头和 `frame-ancestors 'none'`，`/api/` 的头仍只由 Django 输出一份。`scripts/verify_nginx_errors.py` 已加检查 |
| 限流来源 | 原先所有隧道访客共用一个来源地址，任何人每分钟 20 次登录请求即可让其他人登录被拒。现在按 `Cf-Connecting-Ip` 区分，该头经隧道无法伪造（见上文） |
| 仓库内容 | 已跟踪文件中没有密钥、令牌、演示账号邮箱和口令、本机路径和内网地址；`.env` 被忽略且权限 600；gitleaks 扫描 25 个提交无命中 |
| 仍存在的风险 | 见下 |

仍存在的风险：
- 仓库公开，公网地址写在 `report.md` 里。Quick Tunnel 重启后地址会变，旧地址随之失效；汇报结束后执行 `make tunnel-stop`，并删除或改掉演示账号口令。
- 知道某个账号邮箱的人，可以用错误口令连续请求 10 次，让该账号 15 分钟内无法登录（邮箱维度限流）。演示账号的邮箱不在仓库里。
- `sandbox-runner` 挂载宿主 `docker.sock`，等价于宿主 root，只能由后端用令牌调用，脚本只能由模型的工具调用触发，目前模型为 mock、只返回模板文本（按代码判断不会发起工具调用，未单独测试）；换成真实模型并开放技能脚本前要重新评估（见 [security.md](../docs/security.md)）。
- 仓库历史里的提交作者邮箱是真实邮箱（含学校邮箱），在公开仓库上可见；去除需要改写历史并强制推送，需要全组同意。
- 本机除本项目外还监听 22（SSH，`PermitRootLogin yes`）和 9090/1053（mihomo 的控制接口与 DNS，监听所有网卡）。这不属于本项目，但如果这台机器在校园网内，同网段的人可以连到这些端口。
