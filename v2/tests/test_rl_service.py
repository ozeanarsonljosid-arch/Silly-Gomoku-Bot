"""S18.3 的后端测试：一局、批量、重置、状态。"""

from gomoku_v2.rl.tabular.service import (
    new_context,
    reset,
    set_epsilon,
    snapshot,
    step,
    train_many,
)


def test_new_context_is_empty():
    data = snapshot(new_context())

    assert data["games"] == 0
    assert data["table_size"] == 0
    assert data["recent"] == []


def test_step_finishes_a_game_and_fills_the_table():
    context = new_context(seed=1)
    data = step(context)

    assert data["games"] == 1
    assert len(data["board"]) == 9
    assert data["winner"] in (1, 2, None)
    assert data["table_size"] == data["moves"]     # 每手一条
    assert data["recent"] == [data["winner"]]
    assert 0 <= data["last"] < 9
    assert data["board"][data["last"]] != 0          # 最后一手确实是颗子
    assert len(data["sequence"]) == data["moves"]    # 一子一手，顺序完整
    assert all(0 <= i < 9 for i in data["sequence"])


def test_train_many_runs_the_requested_count():
    context = new_context(seed=2)
    data = train_many(context, games=25)

    assert data["games"] == 25
    assert data["table_size"] > 0
    assert len(data["recent"]) == 10              # 只留最近 10 局


def test_train_many_clamps_absurd_counts():
    context = new_context(seed=3)
    data = train_many(context, games=-5)

    assert data["games"] == 0


def test_reset_clears_table_and_stats_but_can_keep_epsilon():
    context = new_context(seed=4)
    train_many(context, games=5)
    set_epsilon(context, 0.7)

    data = reset(context)

    assert data["games"] == 0
    assert data["table_size"] == 0
    assert data["epsilon"] == 0.7                 # 没传 epsilon → 保留


def test_set_epsilon_clamps():
    context = new_context()

    assert set_epsilon(context, 2.0)["epsilon"] == 1.0
    assert set_epsilon(context, -1.0)["epsilon"] == 0.0
