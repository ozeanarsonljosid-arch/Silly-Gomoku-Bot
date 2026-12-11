"""models/linear/features.py 的测试：64 维双视角。"""

from gomoku3.env.board import BLACK, EMPTY, WHITE
from gomoku3.models.linear.features import (
    FEATURE_SIZE, PATTERNS, WINDOW_TOTAL,
    move_features, move_features_fast, window_features,
)


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def mask(pattern: str) -> int:
    value = 0
    for i, ch in enumerate(pattern):
        if ch == "X":
            value |= 1 << i
    return value


def test_empty_board_counts_every_window_on_both_sides():
    feats = window_features(empty_board(), BLACK)
    assert len(feats) == FEATURE_SIZE == 64
    assert feats[0] == WINDOW_TOTAL          # 我方全空窗口
    assert feats[PATTERNS] == WINDOW_TOTAL    # 对方全空窗口
    assert sum(feats) == 2 * WINDOW_TOTAL


def test_one_centre_stone_lands_in_five_single_bit_patterns():
    board = empty_board()
    board[7][7] = BLACK
    feats = window_features(board, BLACK)
    own, opp = feats[:PATTERNS], feats[PATTERNS:]
    for bit in range(5):
        assert own[1 << bit] == 4
    assert own[0] == WINDOW_TOTAL - 20
    assert sum(opp) == WINDOW_TOTAL - 20      # 黑子让对方的 20 个窗口作废


def test_open_three_is_visible_in_both_views():
    board = empty_board()
    for col in (5, 6, 7):
        board[7][col] = BLACK
    feats = window_features(board, BLACK)
    own, opp = feats[:PATTERNS], feats[PATTERNS:]
    assert own[mask("·XXX·")] >= 1           # 活三
    assert own[mask("XXX··")] >= 1           # 眠三
    assert opp != own                         # 两半不同


def test_move_features_equals_counting_after_the_move():
    board = empty_board()
    feats = move_features(board, (7, 7), BLACK)
    after = empty_board()
    after[7][7] = BLACK
    assert feats == window_features(after, BLACK)


def test_fast_features_match_the_full_scan():
    board = empty_board()
    board[7][7] = BLACK
    board[7][8] = WHITE
    board[8][8] = BLACK
    board[6][6] = WHITE
    base = window_features(board, BLACK)
    for move in [(5, 5), (7, 6), (9, 9), (0, 0)]:
        assert move_features_fast(board, move, BLACK, base) == move_features(board, move, BLACK)
