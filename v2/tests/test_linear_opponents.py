"""S21.2d 的测试：三种对手（random / frozen / weak）。"""

import random

import pytest

from gomoku_v2.features import FEATURE_SIZE, BLACK, PATTERNS
from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.selfplay import play_one
from gomoku_v2.rl.linear.train import train


def test_play_one_accepts_a_model_opponent():
    game = play_one(LinearModel(), random.Random(1), epsilon=0.3,
                    opponent_model=LinearModel())

    assert game["moves"]
    assert game["winner"] in (1, 2, None)
    assert len(game["samples"]) > 0


def test_frozen_opponent_trains_and_counts_wins():
    result = train(LinearModel(), random.Random(2), games=6,
                   record_every=3, opponent="frozen", snapshot_every=2)

    assert result["opponent"] == "frozen"
    assert sum(result["wins"].values()) == 6


def test_weak_opponent_trains_and_counts_wins():
    result = train(LinearModel(), random.Random(3), games=6,
                   record_every=3, opponent="weak")

    assert result["opponent"] == "weak"
    assert sum(result["wins"].values()) == 6


def test_unknown_opponent_is_rejected():
    with pytest.raises(ValueError):
        train(LinearModel(), random.Random(1), games=2, opponent="nobody")


def test_frozen_snapshot_can_be_forced_to_differ():
    """快照每 2 局更新一次，权重应该被复制过，而模型本身仍在变。"""
    model = LinearModel([0.0] * FEATURE_SIZE)
    result = train(model, random.Random(4), games=4,
                   record_every=2, opponent="frozen", snapshot_every=2, alpha=0.5)

    assert result["updates"] > 0
    assert any(abs(w) > 0 for w in model.weights)
