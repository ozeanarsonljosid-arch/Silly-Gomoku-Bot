"""S1 的测试：Position 是 15×15、默认值正确、改不动、可比较。"""

from dataclasses import FrozenInstanceError

import pytest

from gomoku_v2.core.position import BLACK, EMPTY, SIZE, WHITE, Position


def empty_board():
    """造一个 15×15 全空的棋盘（元组套元组）。"""
    return tuple(tuple(EMPTY for _ in range(SIZE)) for _ in range(SIZE))


def test_board_is_15_by_15():
    position = Position(board=empty_board())

    assert len(position.board) == SIZE
    assert all(len(row) == SIZE for row in position.board)
    assert all(cell == EMPTY for row in position.board for cell in row)


def test_turn_defaults_to_black():
    position = Position(board=empty_board())

    assert position.turn == BLACK


def test_frozen_cannot_change_turn():
    position = Position(board=empty_board())

    with pytest.raises(FrozenInstanceError):
        position.turn = WHITE


def test_last_move_defaults_to_none():
    position = Position(board=empty_board())

    assert position.last_move is None


def test_two_positions_with_same_board_are_equal():
    a = Position(board=empty_board(), turn=BLACK)
    b = Position(board=empty_board(), turn=BLACK)

    assert a == b
