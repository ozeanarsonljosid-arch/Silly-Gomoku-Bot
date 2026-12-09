"""S18.1 的测试：一局能下完、赢家涨输家跌、和棋不变、表开始有条目。"""

import random

from gomoku_v2.rl.tabular.board3 import BLACK, WHITE, is_over
from gomoku_v2.rl.tabular.explore import ExploreStats
from gomoku_v2.rl.tabular.mc import backfill, play_and_learn, play_game, train
from gomoku_v2.rl.tabular.qtable import QTable


def test_play_game_produces_a_finished_position_and_a_trajectory():
    game = play_game(QTable(), random.Random(1), epsilon=0.5)

    assert is_over(game["board"]) is True
    assert 3 <= len(game["trajectory"]) <= 9
    assert game["winner"] in (None, BLACK, WHITE)


def test_backfill_raises_the_winner_and_lowers_the_loser():
    table = QTable()
    trajectory = [("b1|0", BLACK), ("w1|1", WHITE), ("b2|2", BLACK)]

    updated = backfill(table, trajectory, winner=BLACK, alpha=0.5)

    assert updated == 3
    assert table.get("b1|0") == 0.5     # 赢家：0 → +0.5
    assert table.get("b2|2") == 0.5
    assert table.get("w1|1") == -0.5    # 输家：0 → −0.5


def test_backfill_with_a_draw_leaves_zero_targets_at_zero():
    table = QTable()
    backfill(table, [("x|0", BLACK)], winner=None, alpha=0.5)

    assert table.get("x|0") == 0.0


def test_play_and_learn_fills_the_table_and_counts_the_game():
    table = QTable()
    stats = ExploreStats()

    game = play_and_learn(table, random.Random(2), epsilon=0.2, stats=stats)

    assert len(table) >= 3              # 走过的每一步都进了表
    assert stats.games == 1
    assert stats.steps == len(game["trajectory"])

def test_train_runs_the_requested_number_of_games():
    table = QTable()
    result = train(table, random.Random(5), games=20)

    assert result["games"] == 20
    assert result["stats"].games == 20
    assert sum(result["wins"].values()) == 20
    assert result["table_size"] >= 10      # 20 局后表里已经有东西


def test_train_with_more_games_grows_the_table():
    small = train(QTable(), random.Random(6), games=10)["table_size"]
    big = train(QTable(), random.Random(6), games=60)["table_size"]

    assert big > small

