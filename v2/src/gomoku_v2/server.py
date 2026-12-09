"""HTTP 壳：把请求翻译成 routing 的调用。

这一层只做三件事：解析路径、读 JSON、写响应。
对弈逻辑全在 arena.routing 里，所以这里没有一条规则。
"""

import json
import time
import os
import threading
import webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from gomoku_v2.arena.routing import get_game, post_move
from gomoku_v2.arena.rl_service import (
    new_context,
    reset,
    set_epsilon,
    snapshot,
    step,
    train_many,
)

HOST, PORT = "127.0.0.1", 8000
WEB_DIR = Path(__file__).parent / "web"
SESSIONS: dict = {}
RL = new_context()          # 3×3 表格 RL 沙盘的全局状态


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        started = getattr(self, "_request_started", None)
        if started is not None:
            self._log(started, status)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, name: str) -> None:
        if "/" in name or name.startswith("."):
            return self._send(404, {"error": "not_found"})
        path = WEB_DIR / name
        if not path.is_file():
            return self._send(404, {"error": "not_found"})
        body = path.read_bytes()
        kind = "text/html" if name.endswith(".html") else "application/javascript"
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        started = getattr(self, "_request_started", None)
        if started is not None:
            self._log(started, 200)

    def _log(self, started: float, status: int) -> None:
        """每个请求打一行，方便在黑窗口里看"到底卡在哪一步"。"""
        elapsed = (time.perf_counter() - started) * 1000
        print(f"[{self.command}] {self.path} -> {status} ({elapsed:.0f} ms)", flush=True)

    def do_GET(self) -> None:                     # noqa: N802
        started = time.perf_counter()
        self._request_started = started
        url = urlparse(self.path)
        parts = [p for p in url.path.split("/") if p]
        if parts == ["health"]:
            return self._send(200, {"ok": True})
        if parts == ["rl"]:
            return self._send_file("rl.html")
        if parts == ["rl", "state"]:
            return self._send(200, snapshot(RL))
        if len(parts) == 2 and parts[0] == "games":
            query = parse_qs(url.query)
            color = int(query.get("color", ["1"])[0])
            limit = float(query.get("limit", ["30"])[0])
            bot = query.get("bot", ["v1"])[0]      # 网页默认 v1；测试/调试可传 random
            return self._send(*get_game(SESSIONS, parts[1], color, limit, bot))

        name = "index.html" if url.path in ("/", "") else url.path.lstrip("/")
        return self._send_file(name)

    def do_POST(self) -> None:                    # noqa: N802
        started = time.perf_counter()
        self._request_started = started
        parts = [p for p in urlparse(self.path).path.split("/") if p]

        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad_json"})

        if parts == ["rl", "step"]:
            return self._send(200, step(RL))
        if parts == ["rl", "train"]:
            return self._send(200, train_many(RL, int(body.get("games", 100))))
        if parts == ["rl", "reset"]:
            return self._send(200, reset(RL, body.get("epsilon")))
        if parts == ["rl", "epsilon"]:
            return self._send(200, set_epsilon(RL, body.get("epsilon", 0.2)))

        if len(parts) == 3 and parts[0] == "games" and parts[2] == "moves":
            return self._send(*post_move(SESSIONS, parts[1], body))
        return self._send(404, {"error": "not_found"})

    def log_message(self, fmt: str, *args) -> None:
        pass


def open_browser_later(url: str) -> None:
    """等一下再开浏览器，免得服务还没开始监听就访问。"""
    if os.environ.get("GOMOKU_NO_BROWSER") == "1":
        return
    threading.Timer(0.8, webbrowser.open, args=(url,)).start()


def main() -> None:
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print(f"[backend] 端口 {PORT} 被占用：先关掉另一个 launch.cmd 窗口，再启动", flush=True)
        return
    url = f"http://{HOST}:{PORT}/"
    print(f"[backend] {url}", flush=True)
    open_browser_later(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
