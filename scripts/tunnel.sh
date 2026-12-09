#!/usr/bin/env bash
# 用 Cloudflare Quick Tunnel 把本机前端（默认 5174）暴露到公网，并打印地址。
#   scripts/tunnel.sh        启动并打印 https://xxx.trycloudflare.com
#   scripts/tunnel.sh stop   停止
# 需要 cloudflared（https://github.com/cloudflare/cloudflared/releases）在 PATH 中。
# 无账号的 Quick Tunnel 没有可用性保证，地址每次重启都会变。
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${APP_PORT:-5174}"
BIN="${CLOUDFLARED:-cloudflared}"
LOG=".tunnel.log"; PIDFILE=".tunnel.pid"; URLFILE=".tunnel-url"

if [ "${1:-}" = "stop" ]; then
  [ -f "$PIDFILE" ] && kill "$(cat "$PIDFILE")" 2>/dev/null || true
  rm -f "$PIDFILE" "$URLFILE"; echo "tunnel stopped"; exit 0
fi
[ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null && { echo "已在运行：$(cat "$URLFILE" 2>/dev/null)"; exit 0; }
if ! command -v "$BIN" >/dev/null 2>&1 && [ -x "$HOME/.local/bin/cloudflared" ]; then BIN="$HOME/.local/bin/cloudflared"; fi
command -v "$BIN" >/dev/null 2>&1 || { echo "找不到 cloudflared，请先安装并加入 PATH（或放到 ~/.local/bin）" >&2; exit 1; }
curl -fsS -o /dev/null "http://localhost:${PORT}/health/live/" || { echo "本机服务未就绪：先执行 make up" >&2; exit 1; }

# 申请隧道时直连：经共享 HTTP 代理出口时 Cloudflare 常返回 429。
rm -f "$LOG"
env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
  nohup "$BIN" tunnel --no-autoupdate --url "http://localhost:${PORT}" > "$LOG" 2>&1 &
echo $! > "$PIDFILE"
for _ in $(seq 1 60); do
  url=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1 || true)
  if [ -n "$url" ] && grep -q "Registered tunnel connection" "$LOG"; then echo "$url" | tee "$URLFILE"; exit 0; fi
  kill -0 "$(cat "$PIDFILE")" 2>/dev/null || break
  sleep 1
done
echo "隧道未能建立，日志：$LOG" >&2; tail -5 "$LOG" >&2; exit 1
