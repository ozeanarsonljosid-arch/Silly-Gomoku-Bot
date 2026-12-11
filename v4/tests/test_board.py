"""board.py 的测试：开局、落子、不可变、判胜、满盘、JSON 视图。"""

import pytest

from ozean_v4.env.board import (
    BLACK,
    EMPTY,
    SIZE,
    WHITE,
    Position,
    board_full,
    describe,
    empty_board,
    is_over,
    legal_moves,
    makes_five,
    new_game,
    play,
    winner,
)


def position_with(stones, last_move, turn=WHITE):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(
        board=tuple(tuple(row) for row in board),
        turn=turn,
        last_move=last_move,
    )


def test_new_game_is_empty_and_black_to_move():
    position = new_game()
    assert position.turn == BLACK
    assert position.last_move is None
    assert all(cell == EMPTY for row in position.board for cell in row)
    assert len(legal_moves(position)) == SIZE * SIZE


def test_play_flips_turn_and_keeps_old_position():
    position = new_game()
    after = play(position, (7, 7))

    assert after.turn == WHITE
    assert after.last_move == (7, 7)
    assert after.board[7][7] == BLACK

    assert position.turn == BLACK
    assert position.board[7][7] == EMPTY


def test_play_rejects_bad_moves():
    position = new_game()
    with pytest.raises(ValueError):
        play(position, (SIZE, 0))
    with pytest.raises(ValueError):
        play(position, (-1, 3))

    after = play(position, (7, 7))
    with pytest.raises(ValueError):
        play(after, (7, 7))


def test_makes_five_and_winner():
    board = [list(row) for row in empty_board()]
    for col in range(3, 7):
        board[7][col] = BLACK

    assert makes_five(board, (7, 7), BLACK) is True
    assert makes_five(board, (7, 8), BLACK) is False

    position = position_with(
        [(7, col, BLACK) for col in range(3, 8)],
        last_move=(7, 7),
    )
    assert winner(position) == BLACK
    assert is_over(position) is True


def test_four_is_not_a_win():
    position = position_with(
        [(7, col, BLACK) for col in range(3, 7)],
        last_move=(7, 6),
    )
    assert winner(position) is None
    assert is_over(position) is False


def test_full_board_is_over():
    stones = [
        (row, col, BLACK if (row + col) % 2 == 0 else WHITE)
        for row in range(SIZE)
        for col in range(SIZE)
    ]
    position = position_with(stones, last_move=(14, 13))

    assert board_full(position) is True
    assert is_over(position) is True


def test_describe_shape():
    data = describe(new_game())
    assert data["status"] == "playing"
    assert data["turn"] == BLACK
    assert len(data["board"]) == SIZE
    assert len(data["board"][0]) == SIZE
