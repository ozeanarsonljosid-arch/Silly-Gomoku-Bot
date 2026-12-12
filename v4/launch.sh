#!/usr/bin/env bash
# Ozean-v4 启动脚本（macOS / Linux）
#
# 默认只监听本机（安全）：
#   http://127.0.0.1:8000/
#
# 如果想让同一 Wi-Fi 下的 iPhone/iPad 访问：
#   OZEAN_HOST=0.0.0.0 ./launch.sh
#   然后访问 http://<Mac 局域网 IP>:8000/
#
# 自定义端口：
#   OZEAN_PORT=8080 ./launch.sh
#
# 不自动开浏览器：
#   OZEAN_NO_BROWSER=1 ./launch.sh

set -euo pipefail

cd "$(dirname "$0")"

export PYTHONPATH="$PWD/src"
export OZEAN_HOST="${OZEAN_HOST:-127.0.0.1}"
export OZEAN_PORT="${OZEAN_PORT:-8000}"

echo "Ozean-v4"
echo "  目录：$PWD"
echo "  监听：${OZEAN_HOST}:${OZEAN_PORT}"
echo "  手机：可选 OZEAN_HOST=0.0.0.0 ./launch.sh，再用同一 Wi-Fi 访问"
echo

# 优先使用系统 Python（已装 torch）；没有就退回 uv。
PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1 && python3 -c "import torch" >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1 && python -c "import torch" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if [ -z "$PYTHON_BIN" ] && command -v uv >/dev/null 2>&1; then
  echo "未找到带 torch 的系统 Python，使用 uv run。"
  uv run python -m ozean_v4.api.server &
  SERVER_PID=$!
elif [ -n "$PYTHON_BIN" ]; then
  "$PYTHON_BIN" -m ozean_v4.api.server &
  SERVER_PID=$!
else
  echo "找不到 Python 或 uv。请先安装 Python 3.12+ 和 torch。" >&2
  exit 1
fi

cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

if [ -z "${OZEAN_NO_BROWSER:-}" ]; then
  if command -v open >/dev/null 2>&1; then
    (sleep 2; open "http://127.0.0.1:${OZEAN_PORT}/") >/dev/null 2>&1 || true
  elif command -v xdg-open >/dev/null 2>&1; then
    (sleep 2; xdg-open "http://127.0.0.1:${OZEAN_PORT}/") >/dev/null 2>&1 || true
  fi
fi

wait "$SERVER_PID"
