"""S21.1b 的测试：标签三态、一步更新可手算、δ=0 不动、参数校验。"""

import pytest

from gomoku_v2.features import PATTERNS
from gomoku_v2.rl.linear.model import NORMALIZER, LinearModel
from gomoku_v2.rl.linear.train import sample_target, update


def zero_weights():
    return [0.0] * PATTERNS


def features_with(value: float, index: int = 0):
    vector = [0.0] * PATTERNS
    vector[index] = value
    return tuple(vector)


def test_target_is_plus_one_for_the_winner():
    assert sample_target(1, 1) == 1.0
    assert sample_target(2, 2) == 1.0


def test_target_is_minus_one_for_the_loser():
    assert sample_target(1, 2) == -1.0
    assert sample_target(2, 1) == -1.0


def test_target_is_zero_for_a_draw():
    assert sample_target(None, 1) == 0.0
    assert sample_target(None, 2) == 0.0


def test_one_step_matches_hand_calculation():
    model = LinearModel(zero_weights())
    features = features_with(114.0)        # g0 = 114 / 572 = 0.199...
    samples = [(features, 1)]

    stats = update(model, samples, winner=1, alpha=0.1, frozen=())

    expected = 0.1 * 1.0 * (114.0 / NORMALIZER)
    assert model.weights[0] == pytest.approx(expected)
    assert stats["updates"] == 1
    assert stats["mean_abs_error"] == pytest.approx(1.0)   # Q=0，目标=1


def test_zero_error_leaves_the_weights_alone():
    model = LinearModel(zero_weights())
    model.set_weights([0.0] * PATTERNS)
    # 让 Q 刚好等于目标：w0 = 1/(114/572)
    g = 114.0 / NORMALIZER
    weights = [0.0] * PATTERNS
    weights[0] = 1.0 / g
    model.set_weights(weights)

    stats = update(model, [(features_with(114.0), 1)], winner=1, alpha=0.5, frozen=())

    assert stats["mean_abs_error"] == pytest.approx(0.0, abs=1e-9)
    assert model.weights[0] == pytest.approx(weights[0])


def test_updates_toward_the_target():
    model = LinearModel(zero_weights())
    features = features_with(100.0)
    g = 100.0 / NORMALIZER

    update(model, [(features, 1)], winner=1, alpha=0.1, frozen=())

    q_after = model.weights[0] * g
    assert 0.0 < q_after < 1.0          # 朝 +1 靠近，但一步没到


def test_empty_samples_are_rejected():
    with pytest.raises(ValueError):
        update(LinearModel(zero_weights()), [], winner=1)


def test_set_weights_validates_length():
    with pytest.raises(ValueError):
        LinearModel().set_weights([1.0, 2.0])


def test_weight_change_is_reported():
    model = LinearModel(zero_weights())
    stats = update(model, [(features_with(100.0), 1)], winner=1, alpha=0.1, frozen=())

    assert stats["weight_change"] > 0

def test_default_freezes_low_order_features():
    """默认冻结：下标 0（全空窗口）不动，下标 7（三颗子）会动。"""
    model = LinearModel([0.0] * PATTERNS)
    features = [0.0] * PATTERNS
    features[0] = 100.0      # 低阶
    features[7] = 50.0       # 三连

    update(model, [(tuple(features), 1)], winner=1, alpha=0.1)

    assert model.weights[0] == 0.0
    assert model.weights[7] > 0.0


def test_frozen_empty_learns_everything_again():
    model = LinearModel([0.0] * PATTERNS)
    features = [0.0] * PATTERNS
    features[0] = 100.0

    update(model, [(tuple(features), 1)], winner=1, alpha=0.1, frozen=())

    assert model.weights[0] > 0.0
