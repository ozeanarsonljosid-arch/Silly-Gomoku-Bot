"""S21.2g 的测试：战术护栏（该赢就赢、该堵就堵，不随机）。"""

import random

import pytest

from gomoku_v2.features import BLACK, EMPTY, WHITE
from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.policy import choose, guard_move


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def four_in_a_row(board, player, row=7, cols=(5, 6, 7, 8)):
    for col in cols:
        board[row][col] = player


def test_guard_takes_the_winning_move():
    board = empty_board()
    four_in_a_row(board, BLACK)
    board[7][4] = WHITE          # 只留一个成五点 (7,9)

    assert guard_move(board, BLACK, [(7, 9), (0, 0), (7, 4)]) == (7, 9)


def test_guard_blocks_the_opponent_win():
    board = empty_board()
    four_in_a_row(board, WHITE)
    board[7][4] = BLACK          # 对方只有一个成五点 (7,9)

    assert guard_move(board, BLACK, [(0, 0), (7, 9)]) == (7, 9)


def test_no_guard_when_no_immediate_threat():
    board = empty_board()
    board[7][7] = BLACK

    assert guard_move(board, BLACK, [(0, 0), (1, 1)]) is None


def test_choose_plays_the_win_even_with_epsilon_one():
    board = empty_board()
    four_in_a_row(board, BLACK)
    board[7][4] = WHITE

    move = choose(LinearModel(), board, BLACK, [(7, 9), (0, 0)], random.Random(1), epsilon=1.0)

    assert move == (7, 9)


def test_choose_blocks_even_with_epsilon_one():
    board = empty_board()
    four_in_a_row(board, WHITE)
    board[7][4] = BLACK

    move = choose(LinearModel(), board, BLACK, [(0, 0), (7, 9)], random.Random(1), epsilon=1.0)

    assert move == (7, 9)


def test_guard_can_be_switched_off():
    board = empty_board()
    four_in_a_row(board, WHITE)
    board[7][4] = BLACK

    rng = random.Random(2)
    picks = {
        choose(LinearModel(), board, BLACK, [(0, 0), (7, 9)], rng, epsilon=1.0, guard=False)
        for _ in range(30)
    }

    assert (0, 0) in picks          # 关掉护栏后，随机可能不堵


def test_empty_candidates_still_rejected():
    with pytest.raises(ValueError):
        choose(LinearModel(), empty_board(), BLACK, [], random.Random(1))
