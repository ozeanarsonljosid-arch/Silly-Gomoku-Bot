"""S21.2e 的测试：ε 退火（从 0.2 降到 0.05，单调不反弹）。"""

from gomoku_v2.rl.linear.train import (
    EPSILON_DECAY,
    EPSILON_MIN,
    EPSILON_START,
    epsilon_at,
)


def test_first_episode_starts_at_the_configured_value():
    assert epsilon_at(0) == EPSILON_START == 0.2


def test_decays_monotonically():
    values = [epsilon_at(e) for e in (0, 100, 500, 1000, 5000)]

    assert values == sorted(values, reverse=True)


def test_formula_matches_one_step():
    assert epsilon_at(1) == EPSILON_START * EPSILON_DECAY


def test_never_goes_below_the_floor():
    for episode in (10_000, 100_000, 1_000_000):
        assert epsilon_at(episode) >= EPSILON_MIN
    assert epsilon_at(100_000) == EPSILON_MIN


def test_bad_episode_is_not_special_cased():
    # 负数局号没有意义，但公式仍应给出上限内的值（不崩）
    assert EPSILON_MIN <= epsilon_at(-1) <= 1.0