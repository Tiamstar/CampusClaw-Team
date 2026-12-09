#!/usr/bin/env bash
# One-off headless Chromium measurements (docker run --rm, no compose services). Run from the repo root.
# Prints one JSON line per scenario and writes screenshots to reports/ui/*.png.
set -euo pipefail
cd "$(dirname "$0")/../.."
node reports/ui/build-measure-pages.mjs >/dev/null
IMG=${IMG:-campusclaw-sandbox:local}
run() { # name page width [extra chromium flags]
  local name=$1 page=$2 width=$3; shift 3
  local base=(chromium --headless --no-sandbox --disable-gpu --hide-scrollbars=false --user-data-dir=/tmp/cdp "$@" --window-size=$((width>500?width+50:550)),850 --allow-file-access-from-files "file:///repo/reports/ui/pages/wrap.html?page=$page&w=$width")
  local json
  json=$(docker run --rm -v "$PWD":/repo:ro --entrypoint "${base[0]}" "$IMG" "${base[@]:1}" --virtual-time-budget=3000 --dump-dom 2>/dev/null | grep -o '<pre id="result">[^<]*' | sed 's/<pre id="result">//')
  echo "$name $json"
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/repo:ro -v "$PWD/reports/ui":/out --entrypoint "${base[0]}" "$IMG" "${base[@]:1}" --virtual-time-budget=3000 --screenshot=/out/$name.png >/dev/null 2>&1 || true
}
run nav-375 nav.html 375
run skeleton-375 skeleton.html 375
run skeleton-375-reduced skeleton.html 375 --force-prefers-reduced-motion
run skeleton-1024 skeleton.html 1024
run math-375 math.html 375
run math-control-375 math-control.html 375
run math-1024 math.html 1024
