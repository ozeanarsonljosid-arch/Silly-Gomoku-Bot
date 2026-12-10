"""路由的测试：新建、落子、非法请求、异常转 JSON。"""

import time
import threading

from gomoku_v2.arena.routing import get_game, make_bot, post_move
from gomoku_v2.core.position import BLACK, SIZE, WHITE


def test_get_game_creates_a_session():
    sessions = {}
    status, data = get_game(sessions, "abc")

    assert status == 200
    assert data["status"] == "playing"
    assert data["turn"] == BLACK
    assert len(data["board"]) == SIZE
    assert "abc" in sessions


def test_get_game_is_idempotent():
    sessions = {}
    _, first = get_game(sessions, "abc")
    _, second = get_game(sessions, "abc")

    assert first["board"] == second["board"]


def test_post_move_applies_the_move_and_bot_reply():
    sessions = {}
    get_game(sessions, "abc")
    status, data = post_move(sessions, "abc", {"row": 7, "col": 7})

    assert status == 200
    assert data["turn"] == BLACK
    assert len(sessions["abc"].moves) == 2


def test_post_move_on_unknown_game_is_404():
    status, data = post_move({}, "nope", {"row": 0, "col": 0})

    assert status == 404
    assert data["error"] == "no_such_game"


def test_post_move_rejects_bad_body():
    sessions = {}
    get_game(sessions, "abc")

    assert post_move(sessions, "abc", {})[0] == 400
    assert post_move(sessions, "abc", {"row": "x", "col": 1})[0] == 400
    assert post_move(sessions, "abc", {"row": 99, "col": 0})[0] == 400


def test_human_can_choose_white():
    sessions = {}
    status, data = get_game(sessions, "w", human_color=WHITE)

    assert status == 200
    assert data["human_color"] == WHITE
    assert data["turn"] == WHITE      # bot 已经先走了一手

def test_unknown_bot_is_rejected():
    status, data = get_game({}, "x", bot="nope")

    assert status == 400
    assert data["error"] == "bad_bot"


def test_engine_exception_becomes_a_json_500():
    class Broken:
        name = "broken"

        def choose(self, position):
            raise RuntimeError("引擎炸了")

    sessions = {}
    get_game(sessions, "b", bot="random")
    sessions["b"].bot = Broken()

    status, data = post_move(sessions, "b", {"row": 7, "col": 7})

    assert status == 500
    assert data["error"] == "engine_failed"


def test_snapshot_waits_while_a_move_is_in_progress():
    """GET 不该在 POST 处理中途读到半截状态。"""
    class SlowBot:
        name = "slow"

        def choose(self, position):
            time.sleep(0.25)
            return (0, 0)

    sessions = {}
    get_game(sessions, "s", bot="random")
    session = sessions["s"]
    session.bot = SlowBot()

    started = time.perf_counter()
    worker = threading.Thread(target=lambda: post_move(sessions, "s", {"row": 7, "col": 7}))
    worker.start()
    time.sleep(0.05)                 # 让 POST 先进去拿锁
    get_game(sessions, "s")          # 应当被锁挡住，等 POST 完成
    waited = time.perf_counter() - started
    worker.join()

    assert waited >= 0.2             # 确实等了
    assert sessions["s"].moves       # 且落子已生效，不是半截状态

def test_make_bot_linear_uses_the_v2_weights():
    from gomoku_v2.bots.linear_search_player import LinearSearchPlayer

    bot = make_bot("linear")

    assert isinstance(bot, LinearSearchPlayer)
    assert bot.name == "linear-v2"
    assert len(bot.weights) == 64
