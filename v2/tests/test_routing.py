"""路由的测试：新建、落子、非法请求。"""

from gomoku_v2.arena.routing import get_game, post_move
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
