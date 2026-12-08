"""最小后端：健康检查 + 落子。

所有"判断"都在这里——前端只负责画，不负责规则。
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

# 允许两种启动方式都行：
#   python -m gomoku_dp.server      （当作包，pytest 也走这条）
#   python src\gomoku_dp\server.py  （当脚本，直接双击/命令行跑）
if __package__ in (None, ""):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gomoku_dp.game import Game, IllegalMove
from gomoku_dp.search import Searcher

HOST = "127.0.0.1"  # 只监听本机，外面的机器访问不到
PORT = 8000         # 门牌号；前端将来用 5173

# 电脑思考的预算与深度上限。
# 深度 4 实测 1~2.3 秒一步（每深一层贵约 20 倍）；深度 5 要 10 秒，
# 但两组对局实验（2 vs 3、4 vs 5）都没测出加深更强，所以定在 4 层。
# 想让它在别处跑得快，改这两个数就行（测试里会被调小）。
AI_TIME_MS = 5000
AI_MAX_DEPTH = 4

# 内存里存对局：{game_id: Game}。重启就没了，够用。
GAMES: dict[str, Game] = {}


def route(path: str) -> tuple[int, dict]:
    """GET：把网址变成 (状态码, 响应内容)。纯函数，方便测试。"""
    if path == "/health":
        return 200, {"ok": True, "service": "gomoku-dp", "version": "1.0.0"}

    # GET /games/{id} —— 页面一打开就来问"现在棋盘什么样"
    parts = [p for p in path.split("/") if p]
    if len(parts) == 2 and parts[0] == "games":
        game = GAMES.setdefault(parts[1], Game())
        return 200, {"ok": True, "state": game.state()}

    return 404, {"ok": False, "error": "not_found", "path": path}


def route_post(path: str, body: dict) -> tuple[int, dict]:
    """POST：落子 或 让电脑走一步。

    参数用显式的 body / GAMES，而不是从请求里直接读——
    这样测试可以自己造一局棋，不依赖服务器。
    """
    parts = [p for p in path.split("/") if p]  # "/games/abc/moves" -> ["games","abc","moves"]

    if len(parts) == 3 and parts[0] == "games" and parts[2] in ("moves", "ai-move"):
        game = GAMES.setdefault(parts[1], Game())

        if parts[2] == "moves":
            # 前端会带上"我是哪一方"；对不上就拒绝（防止点错、并发串台）
            player = body.get("player")
            if player is not None and player != game.turn:
                return 400, {"ok": False, "error": "not_your_turn"}
            try:
                game.play(body.get("row"), body.get("col"))
            except IllegalMove as exc:
                return 400, {"ok": False, "error": exc.code}
            return 200, {"ok": True, "state": game.state()}

        # parts[2] == "ai-move"：让搜索挑一步
        searcher = Searcher(time_limit_ms=AI_TIME_MS, max_depth=AI_MAX_DEPTH)
        result = searcher.choose(game)
        if result["row"] is None:
            return 400, {"ok": False, "error": "game_over"}
        game.play(result["row"], result["col"])
        return 200, {
            "ok": True,
            "last_move": {"row": result["row"], "col": result["col"]},
            "ai": {
                "depth": result["depth"],
                "nodes": result["nodes"],
                "score": result["score"],
                # 只有空位很少、跑了精确求解时才有值：1 必胜 / 0 和棋 / -1 必败
                "verdict": result.get("verdict"),
            },
            "state": game.state(),
        }

    return 404, {"ok": False, "error": "not_found", "path": path}


class Handler(BaseHTTPRequestHandler):
    """每来一个 HTTP 请求，这个类就被调用一次。"""

    def _send(self, status: int, body: dict) -> None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        # 前端在 5173，后端在 8000 —— 浏览器默认不信任"跨端口"的请求。
        # 这一行是后端在说："我允许任何来源来问我。"
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self) -> None:
        """浏览器的"预检"：真正发 POST 之前，先问一句"我能发吗"。

        带 JSON 的 POST 一定会触发预检，不回它，浏览器就直接拦掉。
        """
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_GET(self) -> None:
        status, body = route(self.path)
        self._send(status, body)

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        try:
            body = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            self._send(400, {"ok": False, "error": "bad_json"})
            return
        if not isinstance(body, dict):
            self._send(400, {"ok": False, "error": "bad_json"})
            return

        status, payload = route_post(self.path, body)
        self._send(status, payload)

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
