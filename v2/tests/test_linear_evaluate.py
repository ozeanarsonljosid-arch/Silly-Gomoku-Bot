"""S22.1b 的测试：评估口径（黑白各半、计数、模式校验、确定性）。"""

import random

import pytest

from gomoku_v2.features import BLACK, WHITE
from gomoku_v2.rl.linear.evaluate import evaluate, format_result, play_one
from gomoku_v2.rl.linear.model import LinearModel


def test_counts_sum_to_games():
    result = evaluate(LinearModel(), games=20, seed=1)

    assert result["games"] == 20
    assert result["wins"] + result["losses"] + result["draws"] == 20


def test_same_seed_same_result():
    first = evaluate(LinearModel(), games=20, seed=3)
    second = evaluate(LinearModel(), games=20, seed=3)

    assert first == second


def test_sampled_mode_also_works():
    result = evaluate(LinearModel(), games=10, seed=4, mode="sampled")

    assert result["mode"] == "sampled"
    assert result["wins"] + result["losses"] + result["draws"] == 10


def test_unknown_mode_is_rejected():
    with pytest.raises(ValueError):
        evaluate(LinearModel(), games=4, mode="mcts")


def test_non_positive_games_are_rejected():
    with pytest.raises(ValueError):
        evaluate(LinearModel(), games=0)


def test_play_one_returns_a_legal_winner():
    champion = play_one(LinearModel(), random.Random(5), BLACK)

    assert champion in (None, BLACK, WHITE)


def test_format_result_mentions_the_numbers():
    text = format_result("测试", {"games": 10, "mode": "greedy", "wins": 4,
                                 "losses": 3, "draws": 3,
                                 "win_rate": 0.4, "loss_rate": 0.3, "draw_rate": 0.3})

    assert "随机玩家" in text
    assert "10 局" in text
    assert "胜" in text and "负" in text and "和" in text
    assert "40.0%" in text

def test_model_opponent_produces_a_full_round():
    result = evaluate(LinearModel(), games=10, seed=1,
                      opponent_model=LinearModel(), opponent_epsilon=0.0)

    assert result["wins"] + result["losses"] + result["draws"] == 10
    assert "模型对手" in result["opponent"]


def test_identical_weights_split_evenly():
    """两边权重相同且都贪心 → 黑白各半时应严格 5:5。"""
    result = evaluate(LinearModel(), games=10, seed=2,
                      opponent_model=LinearModel(), opponent_epsilon=0.0)

    assert result["wins"] == result["losses"] == 5


def test_model_opponent_is_reproducible():
    first = evaluate(LinearModel(), games=6, seed=3,
                     opponent_model=LinearModel(), opponent_epsilon=0.2)
    second = evaluate(LinearModel(), games=6, seed=3,
                      opponent_model=LinearModel(), opponent_epsilon=0.2)

    assert first == second
