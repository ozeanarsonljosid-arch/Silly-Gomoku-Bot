"""S2 的测试：开局正确、落子翻转、旧局面不变、非法落子抛错。"""

import pytest

from gomoku_v2.core.position import BLACK, EMPTY, SIZE, WHITE, Position
from gomoku_v2.core.rules import new_game, play


def test_new_game_is_empty_and_black_to_move():
    position = new_game()

    assert position.turn == BLACK
    assert position.last_move is None
    assert all(cell == EMPTY for row in position.board for cell in row)


def test_play_flips_turn_and_marks_last_move():
    position = new_game()
    after = play(position, (7, 7))

    assert after.turn == WHITE
    assert after.last_move == (7, 7)
    assert after.board[7][7] == BLACK


def test_play_does_not_mutate_the_old_position():
    position = new_game()
    play(position, (7, 7))

    assert position.board[7][7] == EMPTY      # 旧局面还是空的
    assert position.turn == BLACK             # 旧局面还轮到黑
    assert position.last_move is None


def test_play_rejects_out_of_range():
    position = new_game()

    with pytest.raises(ValueError):
        play(position, (SIZE, 0))
    with pytest.raises(ValueError):
        play(position, (-1, 3))


def test_play_rejects_an_occupied_cell():
    position = new_game()
    after = play(position, (7, 7))

    with pytest.raises(ValueError):
        play(after, (7, 7))
