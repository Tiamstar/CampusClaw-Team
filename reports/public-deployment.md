# 公网访问：Cloudflare 隧道

2026-12-08，本机运行的整套服务通过 Cloudflare Quick Tunnel 暴露到公网，任何人用下面的地址都能访问；四步演示已经从公网地址走通。

| 项 | 内容 |
| --- | --- |
| 公网地址 | `https://blake-pipes-medicaid-phi.trycloudflare.com`（以 `make tunnel` 的输出为准） |
| 方式 | 本机 `make up` 启动 11 个容器，`cloudflared` 把 `http://localhost:5174`（Nginx 前端，反代后端）映射到 `*.trycloudflare.com`，Cloudflare 终止 HTTPS |
| 版本与校验 | cloudflared 2026.12.0，二进制 SHA-256 `55a73f40dfac9bee4a3bde83d8e8ff9364ba35816c4921adca949dc4fb9ba3ef`，与官方发布页公布值一致 |
| 模型 | mock（演示模式）；讲义索引使用本地哈希向量，不调用外部服务 |
| 账号 | 教师 1 个、A 班学生 1 个、B 班学生 1 个，合成账号；凭据不入库，提交时单独提供 |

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

## 限制

- 地址不固定：无账号的 Quick Tunnel 没有可用性保证，`cloudflared` 重启后地址会变，需要更新 [report.md](../report.md) 抬头和本文件。要固定地址需要在 Cloudflare 上有域名，改用命名隧道。
- 服务运行在本机，机器关机、断网或 `cloudflared` 退出时公网不可访问。
- 限流按来源 IP 统计，隧道访客在后端看来共用同一个来源地址（不信任 `Cf-Connecting-Ip`，因为伪造它可以绕过限流），所以访客之间的登录失败计数可能相互影响（未单独验证具体口径，见 [security.md](../docs/security.md) 的限流一节）。演示规模下可接受。
- 注册需要邮箱验证码，验证码发到本机 Mailpit，公网访客收不到，所以公网访客只能使用提供的演示账号。
- `sandbox-runner` 挂载 `docker.sock`（见 [security.md](../docs/security.md)），本机若被攻破风险较大；它不对公网开放，只被后端内部调用。
- 备选方案：`deploy/compose.production.yml` 和 `deploy/Caddyfile` 提供带域名的生产 HTTPS 部署，见 [docs/deployment.md](../docs/deployment.md)，本次没有使用。
