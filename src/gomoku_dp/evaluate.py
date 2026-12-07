"""局面评估 · 两个版本

版本 A（窗口计分，score_for / evaluate）
    572 个"长度 5 的窗口"，按窗口里我方子数给分：0 / 1 / 10 / 100 / 1000 / 100000。
    快，但分不清活三和眠三。

版本 B（威胁计分，threat_score_for / evaluate_patterns）—— 搜索用这个
    同样是 5 格窗口，但权重按"威胁"重排：0 / 1 / 10 / 200 / 20000 / 1000000。
    4 子窗口 = 下一步就成五 → 20200 分级别，比 3 子贵 100 倍。
    跳三、跳四天然被覆盖：它们总会在某个 5 格窗口里露出 3 颗或 4 颗子。

已知短板（第 6 关处理）：
    · 活三 vs 眠三只差 2.6 倍（真正的棋型表能拉到 10 倍）
    · 双活三 / 四三 / 双四没有组合加权，只是相加
    · 长连（六子以上）没有单独判定
"""
from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE

WINDOW = 5
WINDOW_SCORE = (0, 1, 10, 100, 1_000, 100_000)
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))

# ============ 版本 A：窗口计分 ============


def iter_windows(board: list[list[int]]):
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
    opponent = WHITE if player == BLACK else BLACK
    total = 0
    for window in iter_windows(board):
        if opponent in window:
            continue
        total += WINDOW_SCORE[window.count(player)]
    return total


def evaluate(board: list[list[int]], player: int) -> int:
    opponent = WHITE if player == BLACK else BLACK
    return score_for(board, player) - score_for(board, opponent)


# ============ 版本 B：威胁计分（搜索用这个） ============

WIN_SCORE = 1_000_000

# 和版本 A 同为 5 格窗口，但权重按"威胁"重排：
#   4 子 = 下一步就成五 → 比 3 子贵 100 倍
#   5 子 = 已经赢
# 跳三 / 跳四天然被覆盖：它们总会在某些 5 格窗口里露出 3 颗或 4 颗子。
THREAT_SCORE = (0, 1, 10, 200, 20_000, WIN_SCORE)


def threat_score_for(board: list[list[int]], player: int) -> int:
    opponent = WHITE if player == BLACK else BLACK
    total = 0
    for window in iter_windows(board):
        if opponent in window:
            continue
        total += THREAT_SCORE[window.count(player)]
    return total


def evaluate_patterns(board: list[list[int]], player: int) -> int:
    """净分：我方威胁 − 对方威胁。"""
    opponent = WHITE if player == BLACK else BLACK
    return threat_score_for(board, player) - threat_score_for(board, opponent)


# 兼容旧名字（测试与卡片里用过）
pattern_score_for = threat_score_for