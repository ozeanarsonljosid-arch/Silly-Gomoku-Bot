"""S18.35 的测试：RL 路由委托，不认识的路由返回 None。"""

from gomoku_v2.rl.tabular.routes import handle
from gomoku_v2.rl.tabular.service import new_context


def test_unknown_route_returns_none():
    context = new_context()

    assert handle("GET", ["games", "x"], {}, context) is None
    assert handle("POST", ["nope"], {}, context) is None
    assert handle("GET", ["step"], {}, context) is None     # step 只接受 POST


def test_state_route_returns_snapshot():
    status, data = handle("GET", ["state"], {}, new_context())

    assert status == 200
    assert data["games"] == 0
    assert data["table_size"] == 0


def test_step_route_plays_a_game():
    context = new_context(seed=1)
    status, data = handle("POST", ["step"], {}, context)

    assert status == 200
    assert data["games"] == 1
    assert len(data["board"]) == 9
    assert 0 <= data["last"] < 9
    assert len(data["sequence"]) == data["moves"]


def test_train_and_epsilon_and_reset_routes():
    context = new_context(seed=2)

    _, trained = handle("POST", ["train"], {"games": 5}, context)
    assert trained["games"] == 5

    _, changed = handle("POST", ["epsilon"], {"epsilon": 0.6}, context)
    assert changed["epsilon"] == 0.6

    _, cleared = handle("POST", ["reset"], {}, context)
    assert cleared["games"] == 0
    assert cleared["table_size"] == 0
