"""局面评估 · 两个版本

版本 A（窗口计分，`score_for` / `evaluate`）
    把棋盘切成 572 个"长度 5 的窗口"，按窗口里我方子数给分。
    简单、快，但**分不清活三和眠三**——两者都是 3 颗子。

版本 B（棋型计分，`pattern_score_for` / `evaluate_patterns`）
    沿四个方向找出"连续段"，看它的长度和**两端是否被堵**：
        活四（两端空）> 冲四（一端堵）> 活三（两端空）> 眠三（一端堵）
    能正确表达"活三不堵就要死"。

为什么两个都留着：第 6 关要用胜率对比 A 和 B，用实验说话，不是拍脑袋。
"""

from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE

WINDOW = 5  # 五子棋：连续 5 格

# ---------- 版本 A：窗口计分 ----------

WINDOW_SCORE = (0, 1, 10, 100, 1_000, 100_000)

DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def iter_windows(board: list[list[int]]):
    """枚举所有长度 5 的窗口，每个窗口是 5 个格子的值。"""
    for row in range(SIZE):
        for col in range(SIZE - WINDOW + 1):
            yield [board[row][col + i] for i in range(WINDOW)]

    for col in range(SIZE):
        for row in range(SIZE - WINDOW + 1):
            yield [board[row + i][col] for i in range(WINDOW)]

    for row in range(SIZE - WINDOW + 1):
        for col in range(SIZE - WINDOW + 1):
            yield [board[row + i][col + i] for i in range(WINDOW)]

    for row in range(SIZE - WINDOW + 1):
        for col in range(WINDOW - 1, SIZE):
            yield [board[row + i][col - i] for i in range(WINDOW)]


def score_for(board: list[list[int]], player: int) -> int:
    """版本 A：把所有能长成五连的窗口按"已有几子"累加。"""
    opponent = WHITE if player == BLACK else BLACK
    total = 0
    for window in iter_windows(board):
        if opponent in window:
            continue
        total += WINDOW_SCORE[window.count(player)]
    return total


def evaluate(board: list[list[int]], player: int) -> int:
    """版本 A 的净分。"""
    opponent = WHITE if player == BLACK else BLACK
    return score_for(board, player) - score_for(board, opponent)


# ---------- 版本 B：棋型计分 ----------

WIN_SCORE = 1_000_000

# (连续长度, 两端空着的个数) -> 分
# 同长度下，"两端都空"比"一端空"值钱得多，这就是活三 vs 眠三的区别。
RUN_SCORE = {
    (4, 2): 100_000,  # 活四：两头都能长成五 → 基本赢定
    (4, 1): 10_000,   # 冲四：只有一头 → 对手必须堵那一头
    (3, 2): 1_000,    # 活三：对手不堵就变活四 → 必须应对
    (3, 1): 100,      # 眠三
    (2, 2): 100,      # 活二
    (2, 1): 10,       # 眠二
    (1, 2): 1,
}


def _inside(row: int, col: int) -> bool:
    return 0 <= row < SIZE and 0 <= col < SIZE


def _run_score(length: int, open_ends: int) -> int:
    if length >= 5:
        return WIN_SCORE
    return RUN_SCORE.get((length, open_ends), 0)


def pattern_score_for(board: list[list[int]], player: int) -> int:
    """版本 B：沿四个方向找出每一段连续棋子，按"长度 + 两端是否空"计分。

    只从"这一段的起点"开始数（前一个格子不是自己），避免同一段被数多次。
    """
    total = 0

    for drow, dcol in DIRECTIONS:
        for row in range(SIZE):
            for col in range(SIZE):
                if board[row][col] != player:
                    continue

                # 不是这一段的起点（前面还有自己的子）就跳过
                prev_row, prev_col = row - drow, col - dcol
                if _inside(prev_row, prev_col) and board[prev_row][prev_col] == player:
                    continue

                # 数这一段的长度
                length = 0
                r, c = row, col
                while _inside(r, c) and board[r][c] == player:
                    length += 1
                    r += drow
                    c += dcol

                # 两端各空不空（棋盘外算"堵死"）
                open_ends = 0
                if _inside(prev_row, prev_col) and board[prev_row][prev_col] == EMPTY:
                    open_ends += 1
                if _inside(r, c) and board[r][c] == EMPTY:
                    open_ends += 1

                if length >= 5:
                    return WIN_SCORE
                total += _run_score(length, open_ends)

    return total


def evaluate_patterns(board: list[list[int]], player: int) -> int:
    """版本 B 的净分。"""
    opponent = WHITE if player == BLACK else BLACK
    return pattern_score_for(board, player) - pattern_score_for(board, opponent)
