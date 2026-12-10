"""特征提取（叶子模块）：把 15×15 棋盘变成固定长度的数字向量。

━━ v2：双视角（64 维）━━
v1 版只数"自己的棋子"形成的窗口模式，结果是"对方已经四连"在特征里看不出来，
模型因此学不会防守（见 reports/2026-12-10-*.md 的诊断）。

v2 把同一个局面换两边各数一次，拼成 64 维：
    f[0:32]   = 我方棋子的 32 种窗口模式计数
    f[32:64]  = 对方棋子的 32 种窗口模式计数
于是"对方有三连/四连"直接出现在特征里；权重初值取 +v1 与 −v1，
训练起点正好等于 v1 的对称评估 evaluate = score_for(me) − score_for(opp)。

两个视角都遵守同一条规则：含对方棋子的窗口作废（成不了五）。

为什么单独一个模块：
    rl/linear（训练）与 bots（下棋）必须用**同一份定义**，
    所以它不 import 任何内部模块。

模式含义（每个视角 32 类）：
    窗口 5 格编码成 5 位掩码：第 i 位 = 该窗第 i 格是我方子。
    活三  · ● ● ● ·  → 01110（14）
    眠三  ● ● ● · ·  → 00111（7）
    跳三  ● · ● ● ·  → 01101（13）
    被堵的四 ● ● · ● ● → 11011（27）
"""

SIZE = 15
WINDOW = 5
WINDOW_TOTAL = 572
PATTERNS = 1 << WINDOW          # 每个视角 32 类
FEATURE_SIZE = 2 * PATTERNS     # v2 共 64 维
FEATURE_NAME = "window5-dual-v2"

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


def window_counts(board, player):
    """单视角：返回 32 个数（该方自己的窗口模式计数）。

    保留这个函数是因为它仍是 v2 的基础构件；
    对外训练/下棋请用 window_features（64 维）。
    """
    opponent = WHITE if player == BLACK else BLACK
    counts = [0] * PATTERNS
    for cells in WINDOWS:
        mask = _alive_mask(board, cells, player, opponent)
        if mask is not None:
            counts[mask] += 1
    return tuple(counts)


def window_features(board, player):
    """双视角：我方 32 类 + 对方 32 类，共 64 维（不做落子）。"""
    opponent = WHITE if player == BLACK else BLACK
    mine = [0] * PATTERNS
    theirs = [0] * PATTERNS
    for cells in WINDOWS:
        my_mask = _alive_mask(board, cells, player, opponent)
        if my_mask is not None:
            mine[my_mask] += 1
        opp_mask = _alive_mask(board, cells, opponent, player)
        if opp_mask is not None:
            theirs[opp_mask] += 1
    return tuple(mine + theirs)


def move_features(board, move, player):
    """在 board 上让 player 落在 move，再返回 64 维双视角特征。"""
    row, col = move
    cells = [list(line) for line in board]
    cells[row][col] = player
    return window_features(cells, player)


def move_features_single(board, move, player):
    """旧接口：只返回我方 32 维（兼容旧测试/工具）。"""
    row, col = move
    cells = [list(line) for line in board]
    cells[row][col] = player
    return window_counts(cells, player)


def move_features_fast(board, move, player, base):
    """和 move_features 结果相同，但只重算受影响的窗口。

    参数：
        base  落子前的 window_features(board, player)（64 维）

    返回：
        64 维 tuple
    """
    opponent = WHITE if player == BLACK else BLACK
    own = list(base[:PATTERNS])
    opp = list(base[PATTERNS:])

    for index, slot in CELL_WINDOWS[move]:
        cells = WINDOWS[index]

        # 我方视角：这一子让旧掩码的那一位变 1
        my_old = _alive_mask(board, cells, player, opponent)
        if my_old is not None:
            my_new = my_old | (1 << slot)
            own[my_old] -= 1
            own[my_new] += 1

        # 对方视角：这一子让对方这个窗口作废（含我方新子）
        opp_old = _alive_mask(board, cells, opponent, player)
        if opp_old is not None:
            opp[opp_old] -= 1

    return tuple(own + opp)
