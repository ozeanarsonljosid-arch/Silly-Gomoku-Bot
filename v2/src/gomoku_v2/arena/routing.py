"""服务端的路由逻辑：纯函数，不碰 HTTP。

HTTP 层只做两件事：解析请求 → 调这里；把返回值写成响应。
这样路由逻辑可以脱离网络测试。
"""

import threading
from pathlib import Path

from gomoku_v2.arena.session import Session
from gomoku_v2.bots.linear_search_player import DEFAULT_WEIGHTS_PATH, LinearSearchPlayer
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.bots.search_player import SearchPlayer
from gomoku_v2.core.position import BLACK, WHITE

# 网页上的 v1 引擎：5 秒预算、5 层上限（与 v1 网页端一致）
V1_TIME_MS = 5000
V1_MAX_DEPTH = 5

# 网页默认的线性搜索棋手：2 秒预算、迭代加深到 5 层
LINEAR_TIME_MS = 2000
LINEAR_MAX_DEPTH = 5


def make_bot(name: str):
    """按名字造一个 bot；名字不认识返回 None，由调用方给 400。"""
    if name == "random":
        return RandomPlayer()
    if name == "v1":
        return SearchPlayer(time_limit_ms=V1_TIME_MS, max_depth=V1_MAX_DEPTH)
    if name == "linear":
        return LinearSearchPlayer(
            DEFAULT_WEIGHTS_PATH,
            max_depth=LINEAR_MAX_DEPTH,
            time_limit_ms=LINEAR_TIME_MS,
            use_tt=True,
            quiescence=True,
            leaf_mode="static",
            search_radius=2,
            name="linear-v2",
        )
    return None


# 建局也要互斥：两个并发 GET 不能各建一局再互相覆盖
_CREATE_LOCK = threading.Lock()


def get_game(sessions: dict, game_id: str, human_color: int = BLACK,
             move_limit: float = 30.0, bot: str = "random"):
    """取一局；没有就新建。返回 (状态码, 数据)。"""
    if human_color not in (BLACK, WHITE):
        return 400, {"error": "bad_color"}

    with _CREATE_LOCK:
        session = sessions.get(game_id)
        if session is None:
            player = make_bot(bot)
            if player is None:
                return 400, {"error": "bad_bot"}
            session = Session(player, human_color=human_color, move_limit=move_limit)
            sessions[game_id] = session

    with session.lock:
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
        with session.lock:
            return 200, session.human_move((row, col))
    except ValueError as exc:
        return 400, {"error": str(exc)}
    except Exception:                     # noqa: BLE001 - 引擎的意外异常也要变成 JSON
        return 500, {"error": "engine_failed"}
