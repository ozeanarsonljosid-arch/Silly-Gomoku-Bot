"""S20.3p 的测试：ε-greedy 的三种行为（纯贪心 / 纯随机 / 参数校验）。"""

import random

import pytest

from gomoku_v2.features import BLACK, EMPTY
from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.policy import choose


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def test_epsilon_zero_always_follows_the_model():
    board = empty_board()
    for col in (5, 6, 7):
        board[7][col] = BLACK
    model = LinearModel()
    moves = [(0, 0), (7, 8), (7, 4)]

    for _ in range(10):
        assert choose(model, board, BLACK, moves, random.Random(1), epsilon=0.0) == (7, 8)


def test_epsilon_one_is_reproducible_with_a_seed():
    board = empty_board()
    model = LinearModel()
    moves = [(0, 0), (7, 7), (14, 14)]

    first = choose(model, board, BLACK, moves, random.Random(3), epsilon=1.0)
    second = choose(model, board, BLACK, moves, random.Random(3), epsilon=1.0)

    assert first == second
    assert first in moves


def test_returned_move_always_comes_from_the_candidates():
    board = empty_board()
    model = LinearModel()
    moves = [(1, 1), (2, 2), (3, 3)]
    rng = random.Random(9)

    for _ in range(20):
        assert choose(model, board, BLACK, moves, rng, epsilon=0.5) in moves


@pytest.mark.parametrize("epsilon", [-0.1, 1.1])
def test_invalid_epsilon_is_rejected(epsilon):
    with pytest.raises(ValueError):
        choose(LinearModel(), empty_board(), BLACK, [(0, 0)], random.Random(1), epsilon=epsilon)


def test_empty_candidates_are_rejected():
    with pytest.raises(ValueError):
        choose(LinearModel(), empty_board(), BLACK, [], random.Random(1))
