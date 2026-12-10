"""特征提取（叶子模块）：把 15×15 棋盘变成固定长度的数字向量。

为什么单独一个模块：
    rl/linear（训练时）与 bots/LinearPlayer（下棋时）必须用**同一份定义**，
    否则学出来的权重落在另一套特征上就不成立。
    所以它不 import 任何内部模块——谁都能 import 它。

定义沿用 v1 的估值口径：遍历所有"连续 5 格"的窗口（共 572 个），
**跳过含对方棋子的窗口**（被堵死的窗口成不了五，数它只会污染特征），
再按窗口里有几颗我方子分成 6 类计数。
"""

SIZE = 15
WINDOW = 5
WINDOW_TOTAL = 572          # 15×15 棋盘上长度为 5 的窗口总数

BLACK = 1
WHITE = 2
EMPTY = 0

# 四个方向：(行步长, 列步长)
_DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _windows():
    """产出全部 572 个窗口（每个是 5 个 (row, col) 坐标）。"""
    for drow, dcol in _DIRECTIONS:
        for row in range(SIZE):
            for col in range(SIZE):
                end_row = row + drow * (WINDOW - 1)
                end_col = col + dcol * (WINDOW - 1)
                if not (0 <= end_row < SIZE and 0 <= end_col < SIZE):
                    continue
                yield [(row + drow * i, col + dcol * i) for i in range(WINDOW)]


def window_counts(board, player):
    """返回 6 个数：被对方堵死的窗口不计，其余按"含我方几颗子"分类。

    参数：
        board   15×15 的二维序列（tuple/list 均可），取值 0/1/2
        player  1 或 2，表示数谁的子

    返回：
        长度 6 的 tuple；六项之和 = 不含对方棋子的窗口数 ≤ 572，
        空盘时正好是 (572, 0, 0, 0, 0, 0)。
    """
    opponent = WHITE if player == BLACK else BLACK
    counts = [0] * (WINDOW + 1)

    for window in _windows():
        values = [board[row][col] for row, col in window]
        if opponent in values:
            continue
        counts[values.count(player)] += 1

    return tuple(counts)


def move_features(board, move, player):
    """在 board 上让 player 落在 move，再返回落子后的 window_counts。

    参数：
        board   落子前的 15×15 棋盘
        move    (row, col)
        player  1 或 2

    返回：
        长度 6 的 tuple（同 window_counts），即 Q(s, a) = w · f 里的 f(s, a)。
    """
    row, col = move
    cells = [list(line) for line in board]
    cells[row][col] = player
    return window_counts(cells, player)
