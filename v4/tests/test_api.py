"""P6 API 测试：模型列表、开局、落子、非法请求、静态网页。"""

import json
import shutil
import threading
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest

from ozean_v4.api.server import make_server
from ozean_v4.net.model import OzeanNet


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
    ozean = next(model for model in payload["models"] if model["id"] == "ozean-v4")
    assert ozean["guard"] is True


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

def test_server_loads_a_weights_file():
    run_dir = Path(__file__).resolve().parents[1] / "runs" / "_test" / uuid.uuid4().hex
    srv = None
    thread = None
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        weights = run_dir / "weights.pt"
        OzeanNet().save(weights)

        srv = make_server(port=0, simulations=1, weights_path=weights)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()

        status, payload = request_json(srv, "GET", "/v1/models")
        assert status == 200
        model = next(item for item in payload["models"] if item["id"] == "ozean-v4")
        assert model["trained"] is True
        assert model["weights"].endswith("weights.pt")
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()
        if thread is not None:
            thread.join(timeout=2)
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            (run_dir.parent).rmdir()
        except OSError:
            pass

def test_state_includes_move_history(server):
    _, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"model_id": "random", "human_color": 1},
    )
    game_id = data["game_id"]
    assert data["moves"] == []

    _, data = request_json(
        server,
        "POST",
        f"/v1/games/{game_id}/move",
        {"move": [7, 7]},
    )
    assert data["moves"][0] == [7, 7]
    assert len(data["moves"]) == 2


def test_finished_human_game_is_written():
    import uuid
    from ozean_v4.api.server import Game, _save_human_game
    from ozean_v4.env.board import BLACK, WHITE, Position, empty_board

    root = Path(__file__).resolve().parents[1] / "runs" / "_test"
    run_dir = root / uuid.uuid4().hex
    try:
        board = [list(row) for row in empty_board()]
        for col in range(3, 8):
            board[7][col] = BLACK
        position = Position(
            board=tuple(tuple(row) for row in board),
            turn=WHITE,
            last_move=(7, 7),
        )
        game = Game(
            game_id="abcdef123456",
            position=position,
            human_color=BLACK,
            model_id="ozean-v4",
            player=None,
            moves=[(7, col) for col in range(3, 8)],
        )
        _save_human_game(
            game,
            run_dir,
            weights_path=Path("weights.pt"),
            enabled=True,
        )

        files = list(run_dir.rglob("*.json"))
        assert len(files) == 1
        payload = json.loads(files[0].read_text(encoding="utf-8"))
        assert payload["moves"][0] == [7, 3]
        assert payload["winner"] == BLACK
        assert payload["finished"] is True
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            root.rmdir()
        except OSError:
            pass

def test_packages_endpoint_lists_registered_models(server):
    status, data = request_json(server, "GET", "/v1/packages")

    assert status == 200
    ids = {item["id"] for item in data["packages"]}
    assert {"s800", "c100", "v3-teacher", "ref-large"} <= ids
    for item in data["packages"]:
        assert item["simulations"] > 0
        assert item["games"] >= 0


def test_create_game_with_package_id(server):
    status, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"package_id": "random", "human_color": 1},
    )

    assert status == 201
    assert data["package_id"] == "random"
    assert data["moves"] == []


def test_package_games_endpoint_is_empty_or_list(server):
    status, data = request_json(server, "GET", "/v1/packages/s800/games")

    assert status == 200
    assert data["package_id"] == "s800"
    assert isinstance(data["games"], list)

def test_top_k_sampling_keeps_choice_in_top_k():
    import random
    from ozean_v4.api.server import _sample_top_k
    from ozean_v4.env.board import new_game

    pi = [0.0] * 225
    pi[7 * 15 + 7] = 0.5
    pi[7 * 15 + 8] = 0.3
    pi[6 * 15 + 6] = 0.2
    position = new_game()
    allowed = {(7, 7), (7, 8), (6, 6)}

    for seed in range(20):
        move = _sample_top_k(pi, position, 3, random.Random(seed))
        assert move in allowed


def test_top_k_sampling_does_not_override_one_hot():
    import random
    from ozean_v4.api.server import _sample_top_k
    from ozean_v4.env.board import new_game

    pi = [0.0] * 225
    pi[7 * 15 + 7] = 1.0

    assert _sample_top_k(pi, new_game(), 3, random.Random(0)) == (7, 7)

def test_simulations_override_is_echoed(server):
    status, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"package_id": "random", "human_color": 1, "simulations": 800},
    )

    assert status == 201
    assert data["simulations"] == 800


def test_simulations_out_of_range_is_rejected(server):
    status, data = request_json(
        server,
        "POST",
        "/v1/games",
        {"package_id": "random", "human_color": 1, "simulations": 10},
    )

    assert status == 400
    assert "50~5000" in data["error"]

