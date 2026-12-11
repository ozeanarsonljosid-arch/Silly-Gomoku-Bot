"""engine/decode.py 的测试：greedy / δ 邻域抽样 / 退火 / uniform。"""

import random

import pytest

from gomoku3.engine.decode import anneal, greedy, sample, sample_relative, uniform


def test_greedy_takes_the_best():
    assert greedy([(1, 1), (2, 2), (3, 3)], [0.1, 0.5, 0.2]) == (2, 2)


def test_greedy_rejects_empty():
    with pytest.raises(ValueError):
        greedy([], [])


def test_sample_stays_in_the_delta_neighbourhood():
    rng = random.Random(0)
    moves = [(1, 1), (2, 2), (3, 3)]
    scores = [0.50, 0.48, 0.10]
    for _ in range(100):
        assert sample(moves, scores, delta=0.05, temperature=0.02, rng=rng) in {(1, 1), (2, 2)}


def test_annealing_goes_down_and_has_a_floor():
    delta0, temp0 = anneal(0)
    delta5, temp5 = anneal(5)
    delta100, temp100 = anneal(100)
    assert delta0 == pytest.approx(0.15)
    assert delta5 < delta0
    assert delta100 == pytest.approx(0.04)
    assert temp0 == pytest.approx(0.10)
    assert temp100 == pytest.approx(0.02)


def test_uniform_is_reproducible():
    first = [uniform([(1, 1), (2, 2), (3, 3)], random.Random(9)) for _ in range(5)]
    second = [uniform([(1, 1), (2, 2), (3, 3)], random.Random(9)) for _ in range(5)]
    assert first == second

def test_relative_sampling_respects_the_real_spread():
    """分值都在 1e-3 量级时，δ 也要跟着缩小，不能把远处候选算进来。"""
    rng = random.Random(0)
    moves = [(1, 1), (2, 2), (3, 3)]
    scores = [0.0010, 0.0009, 0.0001]
    for _ in range(100):
        assert sample_relative(moves, scores, 0.15, 0.10, rng) in {(1, 1), (2, 2)}


def test_relative_sampling_prefers_forced_wins():
    rng = random.Random(1)
    moves = [(1, 1), (2, 2)]
    scores = [1_000_000.0, 0.1]
    assert sample_relative(moves, scores, 0.15, 0.10, rng) == (1, 1)


def test_relative_sampling_falls_back_to_greedy_when_all_lose():
    rng = random.Random(2)
    moves = [(1, 1), (2, 2)]
    scores = [-1_000_000.0, -1_000_000.0]
    assert sample_relative(moves, scores, 0.15, 0.10, rng) == (1, 1)
