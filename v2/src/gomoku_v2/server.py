"""HTTP 壳：把请求翻译成 routing 的调用。

这一层只做三件事：解析路径、读 JSON、写响应。
对弈逻辑全在 arena.routing 里，所以这里没有一条规则。
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from gomoku_v2.arena.routing import get_game, post_move

HOST, PORT = "127.0.0.1", 8000
SESSIONS: dict = {}


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:                     # noqa: N802
        url = urlparse(self.path)
        parts = [p for p in url.path.split("/") if p]
        if parts == ["health"]:
            return self._send(200, {"ok": True})
        if len(parts) == 2 and parts[0] == "games":
            color = int(parse_qs(url.query).get("color", ["1"])[0])
            return self._send(*get_game(SESSIONS, parts[1], color))
        return self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:                    # noqa: N802
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        if len(parts) == 3 and parts[0] == "games" and parts[2] == "moves":
            length = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "bad_json"})
            return self._send(*post_move(SESSIONS, parts[1], body))
        return self._send(404, {"error": "not_found"})

    def log_message(self, fmt: str, *args) -> None:
        pass


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"[backend] http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
