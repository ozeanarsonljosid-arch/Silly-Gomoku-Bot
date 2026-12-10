"""C2 的测试：实战抽样 = 护栏 → Q 差距截断 → softmax。"""

import random

import pytest

from gomoku_v2.features import BLACK, EMPTY, WHITE
from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.policy import choose_soft


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def four_in_a_row(board, player, row=7, cols=(5, 6, 7, 8)):
    for col in cols:
        board[row][col] = player


def test_guard_still_wins_over_sampling():
    board = empty_board()
    four_in_a_row(board, BLACK)
    board[7][4] = WHITE

    for seed in range(10):
        move = choose_soft(LinearModel(), board, BLACK, [(7, 9), (0, 0)], random.Random(seed))
        assert move == (7, 9)


def test_guard_blocks_the_opponent():
    board = empty_board()
    four_in_a_row(board, WHITE)
    board[7][4] = BLACK

    move = choose_soft(LinearModel(), board, BLACK, [(0, 0), (7, 9)], random.Random(1))

    assert move == (7, 9)


def test_truncation_drops_clearly_worse_moves():
    board = empty_board()
    for col in (5, 6, 7):
        board[7][col] = BLACK

    moves = [(7, 8), (0, 0)]                # (7,8) 成四，分数远高于 (0,0)
    picks = {choose_soft(LinearModel(), board, BLACK, moves, random.Random(seed))
             for seed in range(50)}

    assert picks == {(7, 8)}


def test_equal_scores_spread_across_candidates():
    board = empty_board()
    moves = [(0, 0), (0, 2), (14, 14)]
    picks = {choose_soft(LinearModel(), board, BLACK, moves, random.Random(seed))
             for seed in range(80)}

    assert len(picks) >= 2


def test_same_seed_same_choice():
    board = empty_board()
    moves = [(0, 0), (0, 2), (14, 14)]

    first = choose_soft(LinearModel(), board, BLACK, moves, random.Random(7))
    second = choose_soft(LinearModel(), board, BLACK, moves, random.Random(7))

    assert first == second


def test_choice_always_from_candidates():
    board = empty_board()
    moves = [(1, 1), (2, 2), (3, 3)]
    rng = random.Random(11)

    for _ in range(30):
        assert choose_soft(LinearModel(), board, BLACK, moves, rng) in moves


@pytest.mark.parametrize("kwargs", [{"temperature": 0.0}, {"temperature": -1.0}, {"gap": -0.1}])
def test_bad_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        choose_soft(LinearModel(), empty_board(), BLACK, [(0, 0)], random.Random(1), **kwargs)


def test_empty_candidates_are_rejected():
    with pytest.raises(ValueError):
        choose_soft(LinearModel(), empty_board(), BLACK, [], random.Random(1))
