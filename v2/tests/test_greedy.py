"""S17.1 的测试：ε=0 贪心、ε=1 全探索、同分随机、非法落点拒绝。"""

import random

import pytest

from gomoku_v2.rl.tabular.board3 import BLACK, legal_moves, new_board, play
from gomoku_v2.rl.tabular.greedy import best_moves, choose, move_key
from gomoku_v2.rl.tabular.qtable import QTable


def rng():
    return random.Random(7)


def test_move_key_format():
    board = new_board()

    assert move_key(board, 4) == "000000000|4"


def test_epsilon_zero_always_picks_the_best():
    board = new_board()
    table = QTable()
    table.set(move_key(board, 4), 0.9)
    table.set(move_key(board, 0), -0.5)

    for _ in range(10):
        index, explored = choose(board, table, rng(), epsilon=0.0)
        assert index == 4
        assert explored is False


def test_epsilon_one_always_explores():
    board = new_board()
    table = QTable()
    table.set(move_key(board, 4), 0.9)
    picker = random.Random(11)

    for _ in range(20):
        index, explored = choose(board, table, picker, epsilon=1.0)
        assert explored is True
        assert 0 <= index < 9


def test_ties_among_zeros_are_broken_randomly():
    board = new_board()
    table = QTable()

    assert best_moves(board, table, legal_moves(board)) == list(range(9))

    picks = {choose(board, table, random.Random(seed), epsilon=0.0)[0] for seed in range(20)}
    assert len(picks) > 1          # 不是永远同一格


def test_never_picks_an_occupied_cell():
    board = play(new_board(), 4, BLACK)
    table = QTable()

    for seed in range(20):
        index, _ = choose(board, table, random.Random(seed), epsilon=1.0)
        assert index != 4


def test_rejects_bad_epsilon_and_full_board():
    board = new_board()

    with pytest.raises(ValueError):
        choose(board, QTable(), rng(), epsilon=1.5)

    full = tuple([BLACK] * 9)
    with pytest.raises(ValueError):
        choose(full, QTable(), rng(), epsilon=0.5)
