"""P6 API 测试：模型列表、开局、落子、非法请求、静态网页。"""

import json
import threading
import urllib.error
import urllib.request

import pytest

from ozean_v4.api.server import make_server


@pytest.fixture()
def server():
    srv = make_server(port=0, simulations=2)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)


def base_url(server) -> str:
    host, port = server.server_address
    return f"http://{host}:{port}"


def request_json(server, method: str, path: str, payload=None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        base_url(server) + path,
        data=data,
        headers=headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def count_stones(board) -> int:
    return sum(1 for row in board for cell in row if cell)


def test_models_endpoint(server):
    status, payload = request_json(server, "GET", "/v1/models")

    assert status == 200
    ids = {model["id"] for model in payload["models"]}
    assert ids == {"ozean-v4", "random"}


def test_static_pages_are_served(server):
    with urllib.request.urlopen(base_url(server) + "/", timeout=10) as response:
        html = response.read().decode("utf-8")
    assert "Ozean-v4" in html
    assert 'id="board"' in html

    with urllib.request.urlopen(base_url(server) + "/app.js", timeout=10) as response:
        script = response.read().decode("utf-8")
    assert "newGame" in script


def test_human_black_move_gets_an_engine_reply(server):
    status, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"model_id": "random", "human_color": 1},
    )
    assert status == 201
    game_id = data["game_id"]
    assert count_stones(data["state"]["board"]) == 0

    status, data = request_json(
        server,
        "POST",
        f"/v1/games/{game_id}/move",
        {"move": [7, 7]},
    )
    assert status == 200
    assert data["state"]["board"][7][7] == 1
    assert count_stones(data["state"]["board"]) == 2      # 人 + 电脑
    assert data["state"]["turn"] == 1


def test_human_white_gets_an_engine_opening(server):
    status, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"model_id": "random", "human_color": 2},
    )
    assert status == 201
    assert count_stones(data["state"]["board"]) == 1
    assert data["state"]["turn"] == 2                       # 电脑执黑先下，轮到人下白棋


def test_invalid_move_is_rejected(server):
    _, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"model_id": "random", "human_color": 1},
    )
    game_id = data["game_id"]

    status, payload = request_json(
        server,
        "POST",
        f"/v1/games/{game_id}/move",
        {"move": [15, 0]},
    )
    assert status == 400
    assert "error" in payload


def test_unknown_game_is_404(server):
    status, payload = request_json(server, "GET", "/v1/games/not-a-game")
    assert status == 404
    assert "error" in payload


def test_mcts_model_can_open_a_game(server):
    status, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"model_id": "ozean-v4", "human_color": 2},
    )
    assert status == 201
    assert count_stones(data["state"]["board"]) == 1
    assert data["engine_move"] is not None
