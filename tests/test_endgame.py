"""残局求解器的测试。

重点不是"能跑"，而是**和另一套更笨的实现对拍**：
    被测实现：EndgameSolver（记忆化 + 原地落子/撤销）
    裁判实现：brute_force()（不做记忆化，每层复制整个棋盘）
两套写法完全不同，结论必须一致。
"""

import copy
import random

from gomoku_dp.endgame import DRAW, LOSS, WIN, EndgameSolver, solve
from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE

DIRS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _five(board, row, col, player):
    for dr, dc in DIRS:
        n = 1
        for sign in (1, -1):
            r, c = row + sign * dr, col + sign * dc
            while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
                n += 1
                r += sign * dr
                c += sign * dc
        if n >= 5:
            return True
    return False


def brute_force(board, player, cells):
    """裁判：暴力 minimax，不用记忆化，每层复制棋盘。"""
    empties = [rc for rc in cells if board[rc[0]][rc[1]] == EMPTY]
    if not empties:
        return DRAW, None

    opponent = WHITE if player == BLACK else BLACK
    any_draw = False

    for row, col in empties:
        nxt = copy.deepcopy(board)
        nxt[row][col] = player
        if _five(nxt, row, col, player):
            return WIN, (row, col)
        value, _ = brute_force(nxt, opponent, cells)
        if value == LOSS:
            return WIN, (row, col)
        if value == DRAW:
            any_draw = True

    return (DRAW if any_draw else LOSS), None


def _board(black=(), white=()):
    board = [[EMPTY] * SIZE for _ in range(SIZE)]
    for r, c in black:
        board[r][c] = BLACK
    for r, c in white:
        board[r][c] = WHITE
    return board


# ---------- 已知局面 ----------

WIN_CELLS = [(3, 1), (3, 2), (3, 6), (1, 1), (5, 0)]
WIN_BOARD = _board(
    black=[(3, 3), (3, 4), (3, 5), (5, 5)],
    white=[(3, 0), (5, 1), (5, 2)],
)

DRAW_CELLS = [(2, 2), (3, 4), (4, 3), (1, 4), (4, 2)]
DRAW_BOARD = _board(
    black=[(1, 3), (2, 1), (2, 3), (3, 3), (4, 5)],
    white=[(1, 5), (2, 4), (4, 4), (5, 3)],
)


def test_finds_the_forced_win():
    """黑棋三连两头空：先冲四，对手只能堵一头，另一头成五。"""
    got = solve(WIN_BOARD, BLACK, cells=WIN_CELLS)
    assert got["result"] == WIN
    assert got["move"] == (3, 2)          # 只有这一手能赢


def test_reports_a_draw_when_nobody_can_win():
    got = solve(DRAW_BOARD, BLACK, cells=DRAW_CELLS)
    assert got["result"] == DRAW


def test_refuses_when_there_are_too_many_empty_cells():
    board = _board(black=[(7, 7)])
    got = solve(board, BLACK, max_empty=10)   # 不传 cells → 全盘空位远超 10
    assert got["result"] is None
    assert got["move"] is None


def test_cache_is_reused():
    solver = EndgameSolver()
    solver.solve(WIN_BOARD, BLACK, WIN_CELLS)
    before = solver.hits
    solver.solve(WIN_BOARD, BLACK, WIN_CELLS)
    assert solver.hits > before          # 第二次全部命中缓存


# ---------- 和暴力对拍 ----------

def _random_position(rng, stones, empties):
    """造一个稀疏小局面，并返回要参与计算的那几个空位。"""
    cells = [(r, c) for r in range(3, 12) for c in range(3, 12)]
    rng.shuffle(cells)

    board = [[EMPTY] * SIZE for _ in range(SIZE)]
    play = sorted(cells[:stones + empties])
    for i, (r, c) in enumerate(play[:stones]):
        board[r][c] = BLACK if i % 2 == 0 else WHITE
    return board, play[stones:]


def test_matches_brute_force_on_random_positions():
    rng = random.Random(2026)
    checked = 0
    for _ in range(60):
        board, cells = _random_position(rng, stones=5, empties=4)
        expected, _ = brute_force(board, BLACK, cells)
        got = solve(board, BLACK, cells=cells)
        assert got["result"] == expected, f"对不上：{cells}"
        checked += 1
    assert checked == 60

def test_prefers_an_immediate_five():
    """有一步成五时，必须直接下那一手，而不是绕远路的必胜走法。"""
    board = _board(
        black=[(6, 0), (4, 2), (3, 3), (2, 4)],     # 一条斜线，缺 (5,1)
        white=[(2, 1)],
    )
    cells = [(2, 1), (5, 1), (4, 1)]
    board[2][1] = EMPTY

    got = solve(board, BLACK, cells=cells)
    assert got["result"] == WIN
    assert got["move"] == (5, 1)      # 直接成五的那一手
