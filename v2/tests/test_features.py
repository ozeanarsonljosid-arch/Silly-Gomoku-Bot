"""S20.1b 的测试：特征口径必须和 v1 一致（被堵死的窗口不计）。"""

from gomoku_v2.features import BLACK, EMPTY, WHITE, WINDOW_TOTAL, move_features, window_counts


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def test_empty_board_is_all_zero_stones():
    counts = window_counts(empty_board(), BLACK)

    assert len(counts) == 6
    assert counts == (WINDOW_TOTAL, 0, 0, 0, 0, 0)


def test_one_stone_in_the_centre_sits_in_twenty_windows():
    board = empty_board()
    board[7][7] = BLACK

    counts = window_counts(board, BLACK)

    assert counts[1] == 20          # 四个方向各 5 个窗口
    assert counts[0] == WINDOW_TOTAL - 20
    assert sum(counts) == WINDOW_TOTAL


def test_blocked_windows_are_skipped():
    board = empty_board()
    board[7][7] = BLACK
    board[7][8] = WHITE

    counts = window_counts(board, BLACK)

    # 白子占了 20 个窗口，其中 4 个横窗同时含黑白两子 → 对黑全部作废
    assert counts[1] == 16
    assert counts[0] == WINDOW_TOTAL - 20 - 16
    assert sum(counts) == WINDOW_TOTAL - 20


def test_move_features_equals_counting_after_the_move():
    board = empty_board()

    feats = move_features(board, (7, 7), BLACK)

    after = empty_board()
    after[7][7] = BLACK
    assert feats == window_counts(after, BLACK)


def test_five_in_a_row_produces_one_full_window():
    board = empty_board()
    for col in range(3, 8):
        board[7][col] = BLACK

    counts = window_counts(board, BLACK)

    assert counts[5] == 1           # 恰好 3..7 这五个格构成一个满窗
