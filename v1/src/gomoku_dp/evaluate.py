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


def iter_windows_with_dir(board: list[list[int]]):
    """和 iter_windows 一样，但同时给出方向 (drow, dcol)。

    数"双活三"时必须知道方向：同一个活三的两个窗口方向相同，
    只有**不同方向**才算两个独立威胁。
    """
    for row in range(SIZE):
        for col in range(SIZE - WINDOW + 1):
            yield [board[row][col + i] for i in range(WINDOW)], (0, 1)
    for col in range(SIZE):
        for row in range(SIZE - WINDOW + 1):
            yield [board[row + i][col] for i in range(WINDOW)], (1, 0)
    for row in range(SIZE - WINDOW + 1):
        for col in range(SIZE - WINDOW + 1):
            yield [board[row + i][col + i] for i in range(WINDOW)], (1, 1)
    for row in range(SIZE - WINDOW + 1):
        for col in range(WINDOW - 1, SIZE):
            yield [board[row + i][col - i] for i in range(WINDOW)], (1, -1)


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


def evaluate_with_fours(
    board: list[list[int]], player: int
) -> tuple[int, int, int, int, int]:
    """扫一遍棋盘，同时给出"分数"和四种"致命形状"的计数。

    ── 参数 ──────────────────────────────────────────────
        board  : 15×15 的二维列表，0 = 空、1 = 黑、2 = 白
        player : 站在谁的角度算（1 = 黑，2 = 白）

    ── 返回（5 个整数，顺序不能错）──────────────────────
        net        静态净分 = 我的窗口分 − 对方的窗口分
        my_fours   我的"四"窗口数
        opp_fours  对方的"四"窗口数
        my_threes  我有"三"的**方向数**
        opp_threes 对方有"三"的方向数

    ── 什么叫"四"窗口 ───────────────────────────────────
        长度 5 的格子，里面正好 4 颗我的子、0 颗对方的子。
        这个窗口那个空格，就是我"下一手能成五"的点。

            ● ● ● ● ○   → 算 1 个（这个窗口 4 颗黑子）
            ○ ● ● ● ● ○ → 算 2 个（活四，左右各一个窗口，两头都能成五）
            B ● ● ● ● ○ → 算 1 个（冲四；被堵死的那一边不算）

    ── 什么叫"三的方向数" ───────────────────────────────
        长度 5 的格子里正好 3 颗我的子、0 颗对方的子。
        **同一个方向只算一次**——因为一个三的两端都算同一条线，
        不去重的话，一个普通活三会被数成 2，误判成"双活三"。

            横三 + 竖三   → my_threes = 2（两个方向 → 双活三）
            只有横三      → my_threes = 1（同方向只记一次）

    ── 为什么要单独数这些 ───────────────────────────────
        net 是"静态"的，它不知道轮到谁走：
        双方都有活四时，谁的窗口分高就偏向谁。可真正决定胜负的是先手。
        所以把四个计数交回调用方，由它在叶子处做"谁说话"的判断。
    """
    opponent = WHITE if player == BLACK else BLACK
    mine = theirs = 0                                   # 两边的窗口分（最后相减）
    my_fours = opp_fours = 0                            # 两边各有几个"四"窗口
    my_three_dirs: set[tuple[int, int]] = set()         # 我用方向去重的"三"
    opp_three_dirs: set[tuple[int, int]] = set()

    for window, direction in iter_windows_with_dir(board):
        has_me = player in window
        has_opp = opponent in window
        # 一个窗口里黑白都有 → 谁也连不成五 → 这个窗口对双方都没意义
        if has_me and has_opp:
            continue

        if has_me:
            k = window.count(player)                    # 这个窗口里有我几颗子
            mine += THREAT_SCORE[k]                     # 按子数加分：0/1/10/200/20000/1000000
            if k == 4:
                my_fours += 1                           # 4 颗 → 下一手能成五
            elif k == 3:
                my_three_dirs.add(direction)            # 3 颗 → 记下方向（同向只记一次）
        elif has_opp:
            k = window.count(opponent)
            theirs += THREAT_SCORE[k]
            if k == 4:
                opp_fours += 1
            elif k == 3:
                opp_three_dirs.add(direction)

    # 顺序固定：(净分, 我四, 敌四, 我三方向数, 敌三方向数)
    # 两个不同方向都有三 → 双活三；两个四窗口 → 活四/双四
    return mine - theirs, my_fours, opp_fours, len(my_three_dirs), len(opp_three_dirs)


def evaluate_patterns(board: list[list[int]], player: int) -> int:
    """净分：我方威胁 − 对方威胁。"""
    return evaluate_with_fours(board, player)[0]


# 兼容旧名字（测试与卡片里用过）
pattern_score_for = threat_score_for