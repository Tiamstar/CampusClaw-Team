#!/usr/bin/env bash
# DLV-004：镜像不含密钥、缺少 .env 时 Compose 拒绝启动、前端镜像只含静态产物。任何一项不满足就退出 1。
set -uo pipefail
cd "$(dirname "$0")/.."
PROJECT="${COMPOSE_PROJECT_NAME:-campusclaw-team}"
fail=0; ok() { echo "PASS  $1"; }; bad() { echo "FAIL  $1"; fail=1; }

# 1 缺少 .env 时拒绝启动：在没有 .env 的临时目录里解析 compose 文件，且清掉环境里的同名变量
tmp=$(mktemp -d); cp docker-compose.yml "$tmp/"
if env -u POSTGRES_PASSWORD -u DJANGO_SECRET_KEY -u SANDBOX_TOKEN -u MCP_CAMPUS_TOKEN \
     docker compose --project-directory "$tmp" -f "$tmp/docker-compose.yml" config >"$tmp/out" 2>&1; then
  bad "缺少 .env 时 docker compose config 仍然成功"
elif grep -q "setup_local.py" "$tmp/out"; then ok "缺少 .env 时 Compose 拒绝启动，提示：$(grep -o 'Run python scripts/setup_local.py' "$tmp/out" | head -1)"
else bad "缺少 .env 时 Compose 失败，但提示不含 setup_local.py：$(head -1 "$tmp/out")"; fi
rm -rf "$tmp"

# 2 镜像内没有 .env、没有密钥类环境变量
for svc in backend campus-tools sandbox-runner frontend; do
  image="${PROJECT}-${svc}"
  out=$(docker run --rm --entrypoint sh "$image" -c 'ls -d /app/.env* /.env* 2>/dev/null; env | grep -iE "SECRET|PASSWORD|API_KEY|TOKEN" ' 2>&1 || true)
  if [ -z "$out" ]; then ok "$image：无 .env 文件，环境变量无密钥"; else bad "$image：发现 $out"; fi
done

# 3 前端镜像只含静态产物
listing=$(docker run --rm --entrypoint sh "${PROJECT}-frontend" -c 'ls /usr/share/nginx/html; ls /usr/share/nginx/html | grep -E "^(src|node_modules|package.json|tsconfig.json)$|\.(ts|vue)$"' 2>&1)
if echo "$listing" | grep -qE "^(src|node_modules|package.json|tsconfig.json)$|\.(ts|vue)$"; then bad "前端镜像含源码或构建工具"
else ok "前端镜像只含静态产物：$(echo "$listing" | tr '\n' ' ')"; fi
exit $fail
