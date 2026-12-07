"""局面评估：给一个棋盘打分，数字越大对我方越有利。

方案 A（窗口计分）：
    把所有"长度 5 的连续格子"都枚举出来（横、竖、两种斜），
    对每个窗口看：里面有没有对方子？
      没有 → 数我方子有几个，按 0/1/2/3/4/5 给分
      有   → 这个窗口作废（对方堵死了，长不成五连）

它分不出"活三"和"眠三"（都是 3 颗子），这是它的短板。
第 6 关会拿棋型匹配版跟它对比，用胜率说话。
"""

from gomoku_dp.game import BLACK, SIZE, WHITE

WINDOW = 5  # 五子棋：连续 5 格

# 一个窗口里有 k 个我方子、且没有对方子，值多少分。
# 4 子比 3 子重要得多，5 子直接结束——所以不是线性增长。
WINDOW_SCORE = (0, 1, 10, 100, 1_000, 100_000)


def iter_windows(board: list[list[int]]):
    """枚举所有长度 5 的窗口，每个窗口是 5 个格子的值。"""
    # 横
    for row in range(SIZE):
        for col in range(SIZE - WINDOW + 1):
            yield [board[row][col + i] for i in range(WINDOW)]

    # 竖
    for col in range(SIZE):
        for row in range(SIZE - WINDOW + 1):
            yield [board[row + i][col] for i in range(WINDOW)]

    # 斜右下 ↘
    for row in range(SIZE - WINDOW + 1):
        for col in range(SIZE - WINDOW + 1):
            yield [board[row + i][col + i] for i in range(WINDOW)]

    # 斜左下 ↙
    for row in range(SIZE - WINDOW + 1):
        for col in range(WINDOW - 1, SIZE):
            yield [board[row + i][col - i] for i in range(WINDOW)]


def score_for(board: list[list[int]], player: int) -> int:
    """只算我方：把所有能长成五连的窗口按"已有几子"累加。"""
    opponent = WHITE if player == BLACK else BLACK
    total = 0
    for window in iter_windows(board):
        if opponent in window:
            continue  # 对方挡在里面，这条线废了
        total += WINDOW_SCORE[window.count(player)]
    return total


def evaluate(board: list[list[int]], player: int) -> int:
    """净分：我方得分 − 对方得分。所以"我方视角 +x"就是"对方视角 −x"。"""
    opponent = WHITE if player == BLACK else BLACK
    return score_for(board, player) - score_for(board, opponent)
