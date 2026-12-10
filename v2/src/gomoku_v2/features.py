"""特征提取（叶子模块）：把 15×15 棋盘变成固定长度的数字向量。

为什么单独一个模块：
    rl/linear（训练时）与 bots/LinearPlayer（下棋时）必须用**同一份定义**，
    否则学出来的权重落在另一套特征上就不成立。
    所以它不 import 任何内部模块——谁都能 import 它。

定义直接沿用 v1 的估值口径：把棋盘上所有"连续 5 格"的窗口（共 572 个），
按"窗口里有几颗指定一方的子"分成 6 类，返回 6 个计数。
"""

SIZE = 15
WINDOW = 5
WINDOW_TOTAL = 572          # 15×15 棋盘上长度为 5 的窗口总数

BLACK = 1
WHITE = 2
EMPTY = 0


def window_counts(board, player):
    """返回 6 个数：包含 0/1/2/3/4/5 颗 player 方棋子的窗口数量。

    参数：
        board   15×15 的二维序列（tuple/list 均可），取值 0/1/2
        player  1 或 2，表示数谁的子

    返回：
        长度 6 的 tuple；六项之和恒等于 WINDOW_TOTAL（572）。
        例：空盘 → (572, 0, 0, 0, 0, 0)
    """
    raise NotImplementedError("S20.1b 实现")


def move_features(board, move, player):
    """在 board 上让 player 落在 move，再返回落子后的 window_counts。

    参数：
        board   落子前的 15×15 棋盘
        move    (row, col)
        player  1 或 2

    返回：
        长度 6 的 tuple（同 window_counts）。
        这是 Q(s, a) = w · f 里的 f(s, a)。
    """
    raise NotImplementedError("S20.1b 实现")