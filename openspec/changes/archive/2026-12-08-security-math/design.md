## Context

登录与验证码接口使用 DRF `@throttle_classes`，原先没有按身份的共享计数。助手配置接口 GET 时调用 `load_config`；MCP 客户端 `mcp_client.py` 读取 SSE 或 JSON 响应。数学公式由前端 `renderMarkdown`（marked + DOMPurify）渲染。

## Goals / Non-Goals

- 目标：SM-001 至 SM-004 可由 `core.test_security_math` 与 `frontend/tests/mathMarkdown.test.ts` 判定。
- 非目标：见 `proposal.md` 的 Non-goals。

## Decisions

1. **限流计数放 PostgreSQL。** 表 `core_authratelimit`（`key`、`count`、`expires_at`），键为 `HMAC-SHA256(服务密钥, scope:dimension:identity)`，行锁 `select_for_update` 保证多进程共享额度；到期计数在后续认证请求中顺带删除。备选：进程内存计数。放弃原因：多个 gunicorn 进程各自计数，实际额度被放大；备选：Redis。放弃原因：当前部署没有 Redis，新增依赖成本高于收益。
2. **只存 HMAC，不存原始身份。** 避免限流表成为 IP 与邮箱清单。邮箱先 `strip().lower()` 再计算，大小写与空白不能绕过。
3. **IP 来源。** 默认取 `REMOTE_ADDR`；仅当 `AUTH_TRUST_PROXY_IP=1`（Compose 经配套 Nginx 覆盖 `X-Real-IP`）时取该头。备选：始终信任 `X-Forwarded-For`。放弃原因：客户端可伪造后绕过 IP 限流。
4. **班级隔离不受影响，成员邮箱按角色过滤。** 成员列表先校验调用者是该课程成员（非成员 404，与不存在的课程一致，见 `establish-course-foundation` 的 SEC-005），再按调用者角色决定是否返回 `email`；过滤在服务端序列化时完成，不依赖前端隐藏。
5. **配置 GET 无副作用。** 无记录时返回内存默认值，PUT 在 `Course` 行锁内写入并校验 `revision`；旧的账号私有配置不会被读取或公开。备选：首次 GET 时创建默认记录。放弃原因：GET 产生写入会被预取与爬虫放大，且留下无用记录。
6. **MCP 响应有界。** 在 SSE 分行与 JSON 解析之前按解码后的字节累计，超过 3 MiB 立即停止读取并报错；`tools/call` 55 秒、其他 RPC 15 秒作为整体时限，持续滴流事件不能延长。备选：只设单次读超时。放弃原因：服务端每 10 秒发一个事件即可无限拖延。
7. **公式在渲染前分词。** 先识别代码块与转义美元符号，再让 KaTeX 渲染其余公式，`trust=false`，输出仍经 DOMPurify；单公式过长、未闭合与错误公式降级为文本或可见错误块。备选：渲染后对 HTML 做正则替换。放弃原因：会误改代码块与 HTML 属性。KaTeX 样式和字体随前端打包，不请求第三方 CDN。

## Risks / Trade-offs

- 限流清理在认证请求路径上执行 `DELETE`，规模大时需另测或改为定时清理。
- 同一出口 IP 的多个用户（校园网 NAT）会共享 IP 额度，每分钟 20 次可能影响整班同时登录。
- KaTeX 打包使主 JS 体积增大，构建有体积提示。

## Migration Plan

- `0009_authratelimit`：只新增表。回滚：`python manage.py migrate core 0008`，限流计数丢失，无业务数据影响。
- 升级前备份数据库；在独立库先恢复并迁移。

## Open Questions

- 是否需要在 NAT 场景下放宽 IP 额度，待真实班级登录情况出现后决定。
