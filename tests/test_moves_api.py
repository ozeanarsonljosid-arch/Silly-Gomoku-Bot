"""接口层测试：HTTP 路径 → 规则逻辑 的那一层。

不启动服务器，直接调 route_post()。GAMES 是全局的，所以每个测试前清空。
"""

import pytest

from gomoku_dp import server


@pytest.fixture(autouse=True)
def clean_games():
    server.GAMES.clear()
    yield
    server.GAMES.clear()


def test_move_returns_new_state():
    status, body = server.route_post("/games/g1/moves", {"row": 7, "col": 7})
    assert status == 200
    assert body["ok"] is True
    assert body["state"]["board"][7][7] == 1
    assert body["state"]["turn"] == 2


def test_same_game_id_is_the_same_board():
    server.route_post("/games/g1/moves", {"row": 0, "col": 0})
    _, body = server.route_post("/games/g1/moves", {"row": 0, "col": 1})
    assert body["state"]["board"][0][1] == 2


def test_different_game_ids_are_independent():
    server.route_post("/games/a/moves", {"row": 0, "col": 0})
    status, body = server.route_post("/games/b/moves", {"row": 0, "col": 0})
    assert status == 200
    assert body["state"]["board"][0][0] == 1  # 新的一局，还是黑先


def test_occupied_returns_400_with_code():
    server.route_post("/games/g1/moves", {"row": 3, "col": 3})
    status, body = server.route_post("/games/g1/moves", {"row": 3, "col": 3})
    assert status == 400
    assert body["ok"] is False
    assert body["error"] == "occupied"


def test_missing_fields_return_bad_request():
    status, body = server.route_post("/games/g1/moves", {})
    assert status == 400
    assert body["error"] == "bad_request"


def test_unknown_path_is_404():
    status, body = server.route_post("/nope", {})
    assert status == 404
    assert body["error"] == "not_found"
