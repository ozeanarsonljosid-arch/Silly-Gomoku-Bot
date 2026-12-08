"""静态文件服务器（带"禁止缓存"头）。

为什么不直接用 `python -m http.server`：
    · 它不带任何 Cache-Control，浏览器会把 index.html 缓存起来
    · 于是改了 HTML，浏览器还在跑旧页面（旧页面又指向旧版 JS）
    · 表现就是"我明明改了，怎么还是老样子"

这个版本对每个响应都加上 no-store：
    浏览器每次都要重新问服务器要文件，改了立刻生效。
"""

import functools
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 5173
WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def log_message(self, fmt: str, *args) -> None:
        # 少打点日志，只留错误
        pass


def main() -> None:
    handler = functools.partial(NoCacheHandler, directory=WEB_DIR)
    server = ThreadingHTTPServer((HOST, PORT), handler)
    print(f"[frontend] http://{HOST}:{PORT}  （已禁用缓存）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
