"""S21.2b 的测试：训练循环的局数、胜负和、退火与曲线点。"""

import random

import pytest

from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.train import epsilon_at, train


def test_train_runs_the_requested_games():
    result = train(LinearModel(), random.Random(1), games=6, record_every=2)

    assert result["games"] == 6
    assert result["updates"] > 0
    assert sum(result["wins"].values()) == 6


def test_history_has_one_point_per_record_block():
    result = train(LinearModel(), random.Random(2), games=6, record_every=2)

    assert [point["episode"] for point in result["history"]] == [2, 4, 6]


def test_epsilon_anneals_by_default():
    result = train(LinearModel(), random.Random(3), games=10, record_every=5)

    assert result["epsilon_start"] == epsilon_at(0)
    assert result["epsilon_end"] == epsilon_at(9)
    assert result["epsilon_end"] < result["epsilon_start"]


def test_fixed_epsilon_stays_fixed():
    result = train(LinearModel(), random.Random(4), games=5, record_every=5, epsilon=0.3)

    assert result["epsilon_start"] == 0.3
    assert result["epsilon_end"] == 0.3
    assert all(point["epsilon"] == 0.3 for point in result["history"])


def test_draws_and_losses_are_counted_somewhere():
    result = train(LinearModel(), random.Random(5), games=8, record_every=4)

    assert set(result["wins"]) == {"win", "loss", "draw"}


@pytest.mark.parametrize("games,record_every", [(0, 10), (-1, 10), (10, 0)])
def test_bad_arguments_are_rejected(games, record_every):
    with pytest.raises(ValueError):
        train(LinearModel(), random.Random(1), games=games, record_every=record_every)
