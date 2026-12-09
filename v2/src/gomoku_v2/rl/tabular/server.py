"""3×3 表格 RL 沙盘自己的小程序（port 8100）。

它和 v2 的主服务（port 8000，15×15 人机对弈）互不相干：
    · 不 import 主服务的任何东西
    · 主服务也不知道沙盘的存在
启动：
    python -m gomoku_v2.rl.server        （或双击 launch_lab.cmd）
"""

import json
import os
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from gomoku_v2.rl.tabular.routes import handle
from gomoku_v2.rl.tabular.service import new_context

HOST, PORT = "127.0.0.1", 8100
WEB_DIR = Path(__file__).parent / "web"
STATE = new_context()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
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

    def do_GET(self) -> None:                     # noqa: N802
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        if parts == ["health"]:
            return self._send(200, {"ok": True})
        if parts in ([], ["index.html"]):
            return self._send_file("index.html")
        if parts == ["rl.js"]:
            return self._send_file("rl.js")

        reply = handle("GET", parts, {}, STATE)
        if reply is not None:
            return self._send(*reply)
        return self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:                    # noqa: N802
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad_json"})

        reply = handle("POST", parts, body, STATE)
        if reply is not None:
            return self._send(*reply)
        return self._send(404, {"error": "not_found"})

    def log_message(self, fmt: str, *args) -> None:
        pass


def open_browser_later(url: str) -> None:
    if os.environ.get("GOMOKU_NO_BROWSER") == "1":
        return
    threading.Timer(0.8, webbrowser.open, args=(url,)).start()


def main() -> None:
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError:
        print(f"[lab] 端口 {PORT} 被占用：先关掉另一个沙盘窗口", flush=True)
        return
    url = f"http://{HOST}:{PORT}/"
    print(f"[lab] {url}", flush=True)
    open_browser_later(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()