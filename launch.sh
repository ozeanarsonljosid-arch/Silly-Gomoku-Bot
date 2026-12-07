#!/usr/bin/env bash
# 一键启动（macOS / Linux）。Windows 请双击 launch.cmd。
#
# 做三件事：
#   1. 清掉占用 8000 / 5173 的旧进程（不然新服务起不来，页面还是旧的）
#   2. 启动后端和前端
#   3. 打开浏览器
#
# 停止：在这个终端里按 Ctrl + C，两个服务会一起关掉。

set -u
cd "$(dirname "$0")"

PY=python3
if ! command -v "$PY" >/dev/null 2>&1; then
  if command -v python >/dev/null 2>&1; then
    PY=python
  else
    echo "找不到 python3，请先安装 Python 3.10 以上版本：https://www.python.org/downloads/"
    exit 1
  fi
fi

echo "============================================"
echo "  Gomoku DP  -  start everything"
echo "============================================"
echo

echo "[0/3] 清理占用 8000 / 5173 的旧进程..."
for port in 8000 5173; do
  pids=$(lsof -ti "tcp:$port" 2>/dev/null || true)
  if [ -n "$pids" ]; then
    echo "      端口 $port 被占用，关掉：$pids"
    kill $pids 2>/dev/null || true
  fi
done
echo "      done."
echo

echo "[1/3] backend   http://127.0.0.1:8000"
"$PY" src/gomoku_dp/server.py &
BACKEND_PID=$!

echo "[2/3] frontend  http://127.0.0.1:5173  (no-cache)"
"$PY" scripts/serve_web.py &
FRONTEND_PID=$!

cleanup() {
  echo
  echo "正在关闭两个服务..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

sleep 2

echo "[3/3] opening browser..."
if command -v open >/dev/null 2>&1; then
  open "http://127.0.0.1:5173"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://127.0.0.1:5173" >/dev/null 2>&1 &
else
  echo "      请手动打开 http://127.0.0.1:5173"
fi

echo
echo "两个服务都在跑了。关掉请按 Ctrl + C。"
echo "如果页面还是旧的：在浏览器里按 Cmd + Shift + R（Mac）/ Ctrl + Shift + R。"
echo

wait
