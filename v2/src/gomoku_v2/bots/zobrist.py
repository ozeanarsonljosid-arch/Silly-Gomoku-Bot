"""Zobrist 哈希：给"局面"一个 64 位指纹，供置换表使用。

为什么需要（S22.3）：
    搜索深度到 5 时，同一局面会通过不同走子顺序到达很多次。
    置换表（transposition table）把"算过的局面"存起来，
    命中就直接用，能把节点数砍掉一大半。

做法（与 v1 相同的思路，数值独立生成）：
    · 每个 (格子, 颜色) 预先生成一个 64 位随机数
    · 局面哈希 = 所有棋子对应随机数的按位异或
    · 落子 / 悔子只需再异或一次（O(1)）
"""

import random

from gomoku_v2.core.position import BLACK, SIZE, WHITE

CELLS = SIZE * SIZE

# 棋盘哈希表：两个颜色各 225 个 64 位随机数
ZOBRIST = {}


def init_table(seed: int = 20261210) -> None:
    """（重新）生成随机数表；测试可传固定种子。

    参数：
        seed  随机种子（同种子 → 同一张表）
    """
    raise NotImplementedError("S22.3b 实现")


def board_hash(board) -> int:
    """整盘棋的哈希（对每个非空格异或对应随机数）。

    参数：
        board  15×15 棋盘
    返回：
        64 位整数
    """
    raise NotImplementedError("S22.3b 实现")


def toggle(h: int, row: int, col: int, color: int) -> int:
    """在哈希 h 上"落子/提子"某一格（异或即可，可逆）。

    参数：
        h      当前哈希
        row, col  格子
        color  1 或 2
    返回：
        新的哈希
    """
    raise NotImplementedError("S22.3b 实现")
