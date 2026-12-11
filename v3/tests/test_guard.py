"""engine/guard.py 的测试：成五优先、堵五其次、无威胁返回 None。"""

from gomoku3.engine.guard import forced_move
from gomoku3.env.board import BLACK, WHITE, Position, empty_board, makes_five


def make(stones, turn):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(board=tuple(tuple(row) for row in board), turn=turn, last_move=(0, 0))


def candidates_of(position):
    return [(r, c) for r in range(15) for c in range(15)
            if position.board[r][c] == 0]


def test_takes_the_winning_move():
    position = make([(7, c, BLACK) for c in range(3, 7)], BLACK)
    move = forced_move(position, candidates_of(position))
    assert move in {(7, 2), (7, 7)}


def test_blocks_the_opponent_five():
    position = make([(7, c, WHITE) for c in range(3, 7)], BLACK)
    move = forced_move(position, candidates_of(position))
    assert move in {(7, 2), (7, 7)}


def test_no_tactical_move_returns_none():
    position = make([(7, 7, BLACK), (8, 8, WHITE)], BLACK)
    assert forced_move(position, candidates_of(position)) is None
