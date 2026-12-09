"""S16.2 的测试：3×3 落子、判赢、判满、字符串键。"""

import pytest

from gomoku_v2.rl.tabular.board3 import (
    BLACK,
    EMPTY,
    WHITE,
    is_full,
    is_over,
    key,
    legal_moves,
    new_board,
    play,
    winner,
)


def test_new_board_is_empty_with_nine_moves():
    board = new_board()

    assert len(board) == 9
    assert all(cell == EMPTY for cell in board)
    assert legal_moves(board) == list(range(9))


def test_play_returns_a_new_board_and_does_not_mutate():
    board = new_board()
    after = play(board, 4, BLACK)

    assert after[4] == BLACK
    assert board[4] == EMPTY          # 原棋盘没变
    assert legal_moves(after) == [0, 1, 2, 3, 5, 6, 7, 8]


def test_play_rejects_occupied_and_out_of_range():
    board = play(new_board(), 0, BLACK)

    with pytest.raises(ValueError):
        play(board, 0, WHITE)
    with pytest.raises(ValueError):
        play(board, 9, WHITE)


def test_winner_on_row_column_and_diagonal():
    row = play(play(play(new_board(), 0, BLACK), 1, BLACK), 2, BLACK)
    col = play(play(play(new_board(), 0, WHITE), 3, WHITE), 6, WHITE)
    diag = play(play(play(new_board(), 0, BLACK), 4, BLACK), 8, BLACK)

    assert winner(row) == BLACK
    assert winner(col) == WHITE
    assert winner(diag) == BLACK


def test_two_in_a_row_is_not_a_win():
    board = play(play(new_board(), 0, BLACK), 1, BLACK)

    assert winner(board) is None
    assert is_over(board) is False


def test_full_board_is_over_even_without_winner():
    # 平局摆法：012 / 120 / 201 没有三连
    cells = [BLACK, WHITE, BLACK, WHITE, BLACK, WHITE, WHITE, BLACK, WHITE]
    board = tuple(cells)

    assert winner(board) is None
    assert is_full(board) is True
    assert is_over(board) is True


def test_key_is_nine_characters():
    board = play(play(new_board(), 0, BLACK), 3, WHITE)

    assert key(board) == "100200000"
