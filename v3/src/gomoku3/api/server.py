"""api/server.py —— HTTP 服务。

唯一职责：解析请求 -> 调 registry/players/play -> 返回 JSON。
"""

import json
import os
import threading
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from gomoku3 import human_log, registry
from gomoku3.api.schemas import dump_state, parse_move, parse_position
from gomoku3.env.board import new_game, play
from gomoku3.env.candidates import candidates

WEB_DIR = Path(__file__).resolve().parents[1] / "web"
PLAYER_LOCK = threading.Lock()


def _json(handler, status: int, data) -> None:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _expected_turn(board) -> int:
    """由棋子数推断该谁走：黑先，偶数子轮到黑。"""
    stones = sum(1 for row in board for cell in row if cell)
    return 1 if stones % 2 == 0 else 2


def _players() -> dict:
    """按 id 缓存 Player（网页反复调用，避免每次读权重）。"""
    cache = {}
    for entry in registry.list_models():
        cache[entry["id"]] = None
    return cache


class Handler(BaseHTTPRequestHandler):
    players = _players()

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/v1/models":
            return _json(self, 200, {"models": registry.list_models()})
        if path in ("/", "/index.html"):
            return self._static("index.html")
        if path == "/app.js":
            return self._static("app.js")
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        return _json(self, 404, {"error": "not_found"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return _json(self, 400, {"error": "bad_json"})

        path = self.path.split("?", 1)[0]
        parts = [part for part in path.split("/") if part]

        try:
            if len(parts) == 4 and parts[:2] == ["v1", "models"] and parts[3] == "move":
                return self._model_move(parts[2], body)
            if len(parts) == 3 and parts[:2] == ["v1", "games"] and parts[2] == "open":
                return self._game_open(body)
            if len(parts) == 3 and parts[:2] == ["v1", "games"] and parts[2] == "step":
                return self._game_step(body)
        except Exception as exc:                      # noqa: BLE001
            traceback.print_exc()
            return _json(self, 500, {"error": f"server_failed: {exc}"})
        return _json(self, 404, {"error": "not_found"})

    def _static(self, name: str):
        target = WEB_DIR / name
        if not target.is_file():
            return _json(self, 404, {"error": "not_found"})
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if name.endswith(".html")
                         else "text/javascript; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _model_move(self, model_id: str, body: dict):
        try:
            position = parse_position(body)
        except ValueError as exc:
            return _json(self, 400, {"error": str(exc)})

        player = self.players.get(model_id)
        if player is None:
            player = registry.build_player(model_id)
            if player is None:
                return _json(self, 400, {"error": "bad_model"})
            self.players[model_id] = player

        with PLAYER_LOCK:
            move = player.choose(position)
        return _json(self, 200, {"model": model_id, "move": list(move),
                                 "depth": getattr(player, "last_depth", None)})

    def _game_open(self, body: dict):
        """开一局：人执黑则空盘；人执白则电脑先下一手。"""
        model_id = body.get("model_id", "linear-v3-default")
        game_id = body.get("game_id") or human_log.new_game_id()
        human_color = body.get("human_color", 1)
        if human_color not in (1, 2):
            return _json(self, 400, {"error": "human_color 必须是 1 或 2",
                                     "game_id": game_id})

        position = new_game()
        if human_color == 2:
            player = self.players.get(model_id)
            if player is None:
                player = registry.build_player(model_id)
                if player is None:
                    return _json(self, 400, {"error": "bad_model", "game_id": game_id})
                self.players[model_id] = player
            try:
                with PLAYER_LOCK:
                    bot_move = player.choose(position)
                position = play(position, bot_move)
            except Exception as exc:                  # noqa: BLE001
                traceback.print_exc()
                human_log.log_error(game_id, f"open_failed: {exc}", body)
                return _json(self, 500, {"error": f"engine_failed: {exc}",
                                         "game_id": game_id})
            state = dump_state(position, human_color=human_color, game_id=game_id,
                               bot_move=list(bot_move))
            human_log.log_step(game_id, model_id, None, bot_move,
                               state["board"], state["turn"], state["status"])
            return _json(self, 200, state)

        return _json(self, 200, dump_state(position, human_color=human_color,
                                           game_id=game_id))

    def _game_step(self, body: dict):
        model_id = body.get("model_id", "linear-v3-default")
        game_id = body.get("game_id") or human_log.new_game_id()
        human_color = body.get("human_color", 1)
        try:
            position = parse_position(body)
            human_move = parse_move(body)
        except ValueError as exc:
            human_log.log_error(game_id, str(exc), body)
            return _json(self, 400, {"error": str(exc), "game_id": game_id})

        if human_color not in (1, 2):
            return _json(self, 400, {"error": "human_color 必须是 1 或 2",
                                     "game_id": game_id})
        if position.turn != _expected_turn(position.board):
            human_log.log_error(game_id, "turn mismatch", body)
            return _json(self, 400, {"error": "棋盘与轮次不一致",
                                     "game_id": game_id})
        if position.turn != human_color:
            return _json(self, 400, {"error": "还没轮到你", "game_id": game_id})

        try:
            after_human = play(position, human_move)
        except ValueError as exc:
            human_log.log_error(game_id, str(exc), body)
            return _json(self, 400, {"error": str(exc), "game_id": game_id})

        state = dump_state(after_human, human_move=list(human_move),
                           human_color=human_color, game_id=game_id)
        if state["status"] != "playing":
            human_log.log_step(game_id, model_id, human_move, None,
                               state["board"], state["turn"], state["status"])
            return _json(self, 200, state)

        player = self.players.get(model_id)
        if player is None:
            player = registry.build_player(model_id)
            if player is None:
                return _json(self, 400, {"error": "bad_model"})
            self.players[model_id] = player

        try:
            with PLAYER_LOCK:
                bot_move = player.choose(after_human)
            after_bot = play(after_human, bot_move)
        except Exception as exc:                      # noqa: BLE001
            traceback.print_exc()
            human_log.log_error(game_id, f"engine_failed: {exc}", body)
            return _json(self, 500, {"error": f"engine_failed: {exc}", "game_id": game_id})

        state = dump_state(after_bot, human_move=list(human_move),
                           bot_move=list(bot_move), human_color=human_color,
                           game_id=game_id)
        human_log.log_step(game_id, model_id, human_move, bot_move,
                           state["board"], state["turn"], state["status"])
        return _json(self, 200, state)


class Server(HTTPServer):
    # Windows 上 allow_reuse_address=True 会让两个进程绑同一端口，
    # 结果浏览器连到旧进程；这里显式关掉，冲突时直接报错。
    allow_reuse_address = False


def main(port: int | None = None) -> None:
    port = port or int(os.environ.get("GOMOKU_PORT", "8000"))
    try:
        server = Server(("127.0.0.1", port), Handler)
    except OSError as exc:
        print(f"[gomoku v3] 端口 {port} 无法绑定：{exc}", flush=True)
        print(f"[gomoku v3] 换一个端口试试：launch.cmd {port + 1}", flush=True)
        return

    print(f"v3 web: http://127.0.0.1:{port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
