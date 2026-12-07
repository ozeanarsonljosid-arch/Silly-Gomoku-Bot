"""评估函数测试：分数必须"讲得通"，而不只是"能跑"。

这里特意用相对比较（>、<）而不是写死数字，
因为你以后调整权重时，测试不该跟着全改。
"""

import pytest

from gomoku_dp.evaluate import WINDOW_SCORE, evaluate, iter_windows, score_for
from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE


def empty_board():
    return [[EMPTY] * SIZE for _ in range(SIZE)]


def put(board, row, col, player, length, drow=0, dcol=1):
    for i in range(length):
        board[row + i * drow][col + i * dcol] = player
    return board


def test_empty_board_scores_zero():
    board = empty_board()
    assert score_for(board, BLACK) == 0
    assert evaluate(board, BLACK) == 0


def test_window_count_is_572():
    """4 种方向 × 每个方向的窗口数；这个数字变了说明枚举写错了。"""
    assert len(list(iter_windows(empty_board()))) == 572


def test_single_stone_helps_its_owner():
    board = empty_board()
    board[7][7] = BLACK
    assert score_for(board, BLACK) > 0
    assert score_for(board, WHITE) == 0


def test_four_beats_three():
    three = put(empty_board(), 7, 5, BLACK, 3)
    four = put(empty_board(), 7, 5, BLACK, 4)
    assert score_for(four, BLACK) > score_for(three, BLACK)


def test_blocked_line_is_worth_less():
    open_four = put(empty_board(), 7, 5, BLACK, 4)
    blocked = put(empty_board(), 7, 5, BLACK, 4)
    blocked[7][9] = WHITE  # 右边堵死

    assert score_for(blocked, BLACK) < score_for(open_four, BLACK)


def test_five_scores_the_top_weight():
    board = put(empty_board(), 7, 5, BLACK, 5)
    assert score_for(board, BLACK) >= WINDOW_SCORE[5]


def test_evaluation_is_symmetric():
    board = empty_board()
    put(board, 7, 3, BLACK, 3)
    put(board, 8, 8, WHITE, 2)
    assert evaluate(board, BLACK) == -evaluate(board, WHITE)


def test_score_for_opponent_is_zero_when_only_my_stones():
    board = put(empty_board(), 7, 5, BLACK, 4)
    assert score_for(board, WHITE) == 0

# ---------- 版本 B：棋型计分 ----------

def test_open_three_beats_blocked_three():
    """活三必须明显比眠三值钱——这是版本 A 做不到的。"""
    from gomoku_dp.evaluate import pattern_score_for

    open_three = put(empty_board(), 7, 5, BLACK, 3)
    blocked_three = put(empty_board(), 7, 5, BLACK, 3)
    blocked_three[7][4] = WHITE

    assert pattern_score_for(open_three, BLACK) >= 5 * pattern_score_for(blocked_three, BLACK)


def test_open_four_beats_rush_four():
    from gomoku_dp.evaluate import pattern_score_for

    open_four = put(empty_board(), 7, 5, BLACK, 4)
    rush_four = put(empty_board(), 7, 5, BLACK, 4)
    rush_four[7][4] = WHITE

    assert pattern_score_for(open_four, BLACK) >= 5 * pattern_score_for(rush_four, BLACK)


def test_five_returns_the_win_score():
    from gomoku_dp.evaluate import WIN_SCORE, pattern_score_for

    board = put(empty_board(), 7, 5, BLACK, 5)
    assert pattern_score_for(board, BLACK) == WIN_SCORE


def test_pattern_scores_match_intuition():
    """长度相同，两端都空 > 一端空 > 没有空。"""
    from gomoku_dp.evaluate import pattern_score_for

    def score(blocked_left=False, blocked_right=False):
        b = put(empty_board(), 7, 5, BLACK, 3)
        if blocked_left:
            b[7][4] = WHITE
        if blocked_right:
            b[7][8] = WHITE
        return pattern_score_for(b, BLACK)

    both_open = score()
    one_open = score(blocked_left=True)
    none_open = score(blocked_left=True, blocked_right=True)

    assert both_open > one_open > none_open
