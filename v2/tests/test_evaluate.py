"""S19.2 的测试：评估口径要对，空表应当接近随机。"""

from gomoku_v2.rl.tabular.board3 import BLACK, WHITE
from gomoku_v2.rl.tabular.evaluate import evaluate, format_result, play_one
from gomoku_v2.rl.tabular.qtable import QTable


def test_evaluate_counts_sum_to_games():
    result = evaluate(QTable(), games=20, seed=1)

    assert result["games"] == 20
    assert result["wins"] + result["draws"] + result["losses"] == 20


def test_evaluate_is_deterministic_for_a_seed():
    first = evaluate(QTable(), games=30, seed=3)
    second = evaluate(QTable(), games=30, seed=3)

    assert first == second


def test_play_one_returns_a_legal_winner():
    champion = play_one(QTable(), __import__("random").Random(5), BLACK)

    assert champion in (None, BLACK, WHITE)


def test_format_result_mentions_all_four_numbers():
    text = format_result("测试", {"games": 10, "wins": 4, "draws": 3, "losses": 3,
                                 "win_rate": 0.4, "draw_rate": 0.3})

    assert "10 局" in text
    assert "胜" in text and "4" in text
    assert "和" in text and "3" in text
    assert "负" in text
