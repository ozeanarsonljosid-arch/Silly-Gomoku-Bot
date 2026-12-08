"""S3 的测试：横/竖/斜连五判赢，四颗不算，满盘算结束。"""

from gomoku_v2.core.position import BLACK, EMPTY, SIZE, WHITE, Position
from gomoku_v2.core.result import board_full, is_over, winner
from gomoku_v2.core.rules import empty_board


def position_with(stones, last_move, turn=WHITE):
    """stones: [(row, col, player), ...]，直接造一个局面（不经过 play）。"""
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(
        board=tuple(tuple(row) for row in board),
        turn=turn,
        last_move=last_move,
    )


def test_horizontal_five_wins():
    stones = [(7, c, BLACK) for c in range(3, 8)]
    position = position_with(stones, last_move=(7, 7))

    assert winner(position) == BLACK
    assert is_over(position) is True


def test_vertical_five_wins():
    stones = [(r, 7, BLACK) for r in range(3, 8)]
    position = position_with(stones, last_move=(7, 7))

    assert winner(position) == BLACK


def test_diagonal_five_wins():
    stones = [(r, r, WHITE) for r in range(3, 8)]
    position = position_with(stones, last_move=(7, 7), turn=BLACK)

    assert winner(position) == WHITE


def test_four_in_a_row_is_not_a_win():
    stones = [(7, c, BLACK) for c in range(3, 7)]
    position = position_with(stones, last_move=(7, 6))

    assert winner(position) is None
    assert is_over(position) is False


def test_empty_position_has_no_winner_and_is_not_over():
    position = Position(board=empty_board())

    assert winner(position) is None
    assert is_over(position) is False


def test_full_board_is_over():
    stones = []
    for row in range(SIZE):
        for col in range(SIZE):
            stones.append((row, col, BLACK if (row + col) % 2 == 0 else WHITE))
    position = position_with(stones, last_move=(14, 13))

    assert board_full(position) is True
    assert is_over(position) is True
