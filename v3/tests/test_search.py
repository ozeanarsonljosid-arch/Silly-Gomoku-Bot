"""engine/search.py 的测试：成五、堵四、合法落点、时间预算。"""

import random
import time

from gomoku3.engine.search import search
from gomoku3.env.board import BLACK, WHITE, Position, empty_board, is_over
from gomoku3.env.candidates import candidates
from gomoku3.models.linear.model import LinearModel


def make(stones, turn):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(board=tuple(tuple(row) for row in board), turn=turn, last_move=(0, 0))


def test_finds_the_winning_move():
    position = make([(7, c, BLACK) for c in range(3, 7)], BLACK)
    model = LinearModel()
    moves = candidates(position.board, 3)
    move, value, values, depth = search(position, model, moves, budget_ms=200, max_depth=3)
    assert move in {(7, 2), (7, 7)}
    assert value > 0


def test_blocks_an_immediate_loss():
    position = make([(7, c, WHITE) for c in range(3, 7)], BLACK)
    model = LinearModel()
    moves = candidates(position.board, 3)
    move, _, values, _ = search(position, model, moves, budget_ms=300, max_depth=3)
    assert move in {(7, 2), (7, 7)}


def test_returns_a_legal_move_and_respects_budget():
    position = make([(7, 7, BLACK), (8, 8, WHITE), (6, 6, BLACK)], BLACK)
    model = LinearModel()
    moves = candidates(position.board, 3)
    started = time.perf_counter()
    move, _, values, depth = search(position, model, moves, budget_ms=100, max_depth=3)
    elapsed = time.perf_counter() - started
    assert move in set(moves)
    assert elapsed < 2.0
    assert depth >= 1
