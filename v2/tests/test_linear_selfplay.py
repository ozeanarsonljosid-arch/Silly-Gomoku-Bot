"""S20.3b 的测试：一局能下完、样本数对得上、特征是落子前的。"""

import random

from gomoku_v2.features import BLACK, FEATURE_SIZE, WHITE, move_features
from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.selfplay import play_one


def test_a_game_finishes_and_returns_everything():
    game = play_one(LinearModel(), random.Random(1), epsilon=1.0)

    assert len(game["board"]) == 15
    assert game["winner"] in (1, 2, None)
    assert game["moves"]
    assert 0 < len(game["samples"]) <= len(game["moves"])


def test_samples_cover_exactly_the_policy_side_moves():
    game = play_one(LinearModel(), random.Random(2), epsilon=1.0, policy_color=BLACK)

    black_moves = len(game["moves"][::2])        # 黑先，黑在第 0、2、4… 手
    assert len(game["samples"]) == black_moves
    assert all(player == BLACK for _, player in game["samples"])


def test_samples_record_features_before_the_stone_is_placed():
    game = play_one(LinearModel(), random.Random(3), epsilon=1.0, policy_color=BLACK)

    first_features, first_player = game["samples"][0]
    expected = move_features([[0] * 15 for _ in range(15)], game["moves"][0], BLACK)

    assert first_player == BLACK
    assert first_features == expected
    assert len(first_features) == FEATURE_SIZE


def test_same_seed_replays_the_same_game():
    first = play_one(LinearModel(), random.Random(4), epsilon=1.0)
    second = play_one(LinearModel(), random.Random(4), epsilon=1.0)

    assert first["moves"] == second["moves"]
    assert first["winner"] == second["winner"]


def test_policy_can_play_white():
    game = play_one(LinearModel(), random.Random(5), epsilon=1.0, policy_color=WHITE)

    assert all(player == WHITE for _, player in game["samples"])
    white_moves = len(game["moves"][1::2])       # 白在第 1、3、5… 手
    assert len(game["samples"]) == white_moves
