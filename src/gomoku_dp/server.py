"""只回答一个健康检查的最小后端。

这一步刻意不装任何第三方库：只为了让"8000 端口上有个程序在跑"这件事先成立。
后面所有功能，都长在这个架子上。
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"  # 只监听本机，外面的机器访问不到
PORT = 8000         # 门牌号；前端将来用 5173


def route(path: str) -> tuple[int, dict]:
    """把网址变成 (状态码, 响应内容)。

    这是一个"纯函数"：不碰网络、不碰文件，所以测试可以直接调用它。
    把"能测的部分"和"要联网的部分"分开，是后面所有代码的固定写法。
    """
    if path == "/health":
        return 200, {"ok": True, "service": "gomoku-dp", "version": "0.1.0"}
    return 404, {"ok": False, "error": "not_found", "path": path}


class Handler(BaseHTTPRequestHandler):
    """每来一个 HTTP 请求，这个类就被调用一次。"""

    def do_GET(self) -> None:
        status, body = route(self.path)
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args) -> None:
        # 默认日志太长，换成一行，方便你对着终端看每个请求
        print(f"[backend] {format % args}")


def main() -> None:
    server = HTTPServer((HOST, PORT), Handler)
    print(f"[backend] 已启动 http://{HOST}:{PORT}")
    print("[backend] 试一试 http://127.0.0.1:8000/health")
    print("[backend] 按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[backend] 已停止")


if __name__ == "__main__":
    main()
