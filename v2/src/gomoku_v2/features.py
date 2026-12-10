"""特征提取（叶子模块）：把 15×15 棋盘变成固定长度的数字向量。

为什么单独一个模块：
    rl/linear（训练时）与 bots/LinearPlayer（下棋时）必须用**同一份定义**，
    否则学出来的权重落在另一套特征上就不成立。
    所以它不 import 任何内部模块——谁都能 import 它。

定义（32 种窗口模式）：
    遍历所有"连续 5 格"的窗口（共 572 个），跳过含对方棋子的窗口；
    把剩下的窗口编码成 5 位掩码：第 i 位 = 该窗第 i 格是我方子。
    掩码取值 0..31，共 32 类，返回每类出现的次数。

    这样能区分 v1 分不清的形状：
        活三  · ● ● ● ·  → 掩码 01110（十进制 14）
        眠三  ● ● ● · ·  → 掩码 00111（7）
        跳三  ● · ● ● ·  → 掩码 01101（13）
        被堵的四 ● ● · ● ● → 掩码 11011（27）
"""

SIZE = 15
WINDOW = 5
WINDOW_TOTAL = 572          # 15×15 棋盘上长度为 5 的窗口总数
PATTERNS = 1 << WINDOW      # 32 种掩码模式

BLACK = 1
WHITE = 2
EMPTY = 0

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
    """返回 32 个数：每种"我方棋子分布模式"出现的窗口数量。

    参数：
        board   15×15 的二维序列（tuple/list 均可），取值 0/1/2
        player  1 或 2，表示数谁的子

    返回：
        长度 32 的 tuple。下标 m 表示"第 i 格是我方子当且仅当 m 的第 i 位为 1"。
        含对方棋子的窗口不计入任何一类，因此 32 项之和 ≤ 572，
        空盘时等于 572（全部落在下标 0）。
    """
    opponent = WHITE if player == BLACK else BLACK
    counts = [0] * PATTERNS

    for window in _windows():
        mask = 0
        alive = True
        for i, (row, col) in enumerate(window):
            value = board[row][col]
            if value == opponent:
                alive = False
                break
            if value == player:
                mask |= 1 << i
        if alive:
            counts[mask] += 1

    return tuple(counts)


# 落一子只影响经过该格的窗口；预先建好"格子 → 窗口"的索引
WINDOWS = tuple(_windows())
CELL_WINDOWS = {}
for _index, _cells in enumerate(WINDOWS):
    for _slot, _cell in enumerate(_cells):
        CELL_WINDOWS.setdefault(_cell, []).append((_index, _slot))


def _alive_mask(board, cells, player, opponent):
    mask = 0
    for i, (row, col) in enumerate(cells):
        value = board[row][col]
        if value == opponent:
            return None
        if value == player:
            mask |= 1 << i
    return mask


def move_features_fast(board, move, player, base):
    """和 move_features 结果相同，但只重算受影响的窗口。

    参数：
        base  = window_counts(落子前的棋盘, player) 的结果
                由调用方算一次，供所有候选点共用
    返回：
        长度 32 的 tuple（与 move_features 完全一致）
    """
    opponent = WHITE if player == BLACK else BLACK
    counts = list(base)

    for index, slot in CELL_WINDOWS[move]:
        cells = WINDOWS[index]
        old_mask = _alive_mask(board, cells, player, opponent)
        if old_mask is None:
            continue
        new_mask = old_mask | (1 << slot)
        counts[old_mask] -= 1
        counts[new_mask] += 1

    return tuple(counts)


def move_features(board, move, player):
    """在 board 上让 player 落在 move，再返回落子后的 window_counts。

    参数：
        board   落子前的 15×15 棋盘
        move    (row, col)
        player  1 或 2

    返回：
        长度 32 的 tuple（同 window_counts），即 Q(s, a) = w · f 里的 f(s, a)。
    """
    row, col = move
    cells = [list(line) for line in board]
    cells[row][col] = player
    return window_counts(cells, player)
