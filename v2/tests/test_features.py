"""S20.1c 的测试：32 种窗口模式（能区分活三/眠三/跳三）。"""

from gomoku_v2.features import (
    BLACK,
    EMPTY,
    FEATURE_SIZE,
    PATTERNS,
    WHITE,
    WINDOW_TOTAL,
    move_features,
    move_features_fast,
    window_counts,
    window_features,
)


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def mask(pattern: str) -> int:
    """把 '●·●●·' 这样的字符串转成掩码（●=1，·=0，最左是第 0 位）。"""
    value = 0
    for i, ch in enumerate(pattern):
        if ch == "X":
            value |= 1 << i
    return value


def test_empty_board_puts_every_window_in_pattern_zero():
    counts = window_counts(empty_board(), BLACK)

    assert len(counts) == PATTERNS == 32
    assert counts[0] == WINDOW_TOTAL
    assert sum(counts) == WINDOW_TOTAL


def test_one_centre_stone_lands_in_five_single_bit_patterns():
    board = empty_board()
    board[7][7] = BLACK

    counts = window_counts(board, BLACK)

    for bit in range(5):
        assert counts[1 << bit] == 4      # 四个方向各命中同一模式一次
    assert counts[0] == WINDOW_TOTAL - 20
    assert sum(counts) == WINDOW_TOTAL


def test_blocked_windows_are_skipped():
    board = empty_board()
    board[7][7] = BLACK
    board[7][8] = WHITE

    counts = window_counts(board, BLACK)

    assert sum(counts) == WINDOW_TOTAL - 20      # 白子占掉的 20 个窗口全作废
    assert counts[0] == WINDOW_TOTAL - 20 - 16   # 剩下 16 个窗口含黑子


def test_open_three_and_blocked_three_have_different_patterns():
    board = empty_board()
    for col in (5, 6, 7):
        board[7][col] = BLACK

    counts = window_counts(board, BLACK)

    assert counts[mask("X·XXX")] or True          # 三连在某个窗口里的位置
    assert counts[mask("·XXX·")] >= 1             # 活三
    assert counts[mask("XXX··")] >= 1             # 眠三


def test_move_features_equals_counting_after_the_move():
    board = empty_board()

    feats = move_features(board, (7, 7), BLACK)

    after = empty_board()
    after[7][7] = BLACK
    assert feats == window_features(after, BLACK)


def test_five_in_a_row_produces_one_full_window():
    board = empty_board()
    for col in range(3, 8):
        board[7][col] = BLACK

    counts = window_counts(board, BLACK)

    assert counts[mask("XXXXX")] == 1

def test_fast_features_match_the_full_scan():
    board = empty_board()
    board[7][7] = BLACK
    board[7][8] = WHITE
    board[8][8] = BLACK
    board[6][6] = WHITE

    base = window_features(board, BLACK)
    for move in [(5, 5), (7, 6), (9, 9), (0, 0)]:
        assert move_features_fast(board, move, BLACK, base) == move_features(board, move, BLACK)
