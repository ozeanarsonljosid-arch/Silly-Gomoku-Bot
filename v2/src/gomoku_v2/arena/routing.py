"""服务端的路由逻辑：纯函数，不碰 HTTP。

HTTP 层将来只做两件事：解析请求 → 调这里；把返回值写成响应。
这样路由逻辑可以脱离网络测试。
"""

from gomoku_v2.arena.session import Session
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.core.position import BLACK, WHITE


def get_game(sessions: dict, game_id: str, human_color: int = BLACK,
             move_limit: float = 30.0):
    """取一局；没有就新建。返回 (状态码, 数据)。"""
    if human_color not in (BLACK, WHITE):
        return 400, {"error": "bad_color"}

    session = sessions.get(game_id)
    if session is None:
        session = Session(RandomPlayer(), human_color=human_color, move_limit=move_limit)
        sessions[game_id] = session
    return 200, session.snapshot()


def post_move(sessions: dict, game_id: str, body: dict):
    """人落一子，bot 自动回一手。返回 (状态码, 数据)。"""
    session = sessions.get(game_id)
    if session is None:
        return 404, {"error": "no_such_game"}

    try:
        row, col = int(body["row"]), int(body["col"])
    except (KeyError, TypeError, ValueError):
        return 400, {"error": "bad_request"}

    try:
        return 200, session.human_move((row, col))
    except ValueError as exc:
        return 400, {"error": str(exc)}
