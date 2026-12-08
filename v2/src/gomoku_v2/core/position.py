"""局面快照（不可变）。

设计依据：docs/decisions.md 的 D6 —— bot 拿到的是"照片"，不是真棋局。
想改局面就造一个新的，旧对象永远不变。
"""

from dataclasses import dataclass

# 三种格子的取值
BLACK, WHITE, EMPTY = 1, 2, 0

# 棋盘边长
SIZE = 15


@dataclass(frozen=True)
class Position:
    """一局棋在某一刻的完整快照。

    字段：
        board      15×15 的元组，0 空 / 1 黑 / 2 白
        turn       轮到谁（1 黑 / 2 白）
        last_move  上一手落在哪；(row, col) 或 None

    frozen=True 的含义：创建之后任何赋值都会抛异常。
    """

    board: tuple
    turn: int = BLACK
    last_move: tuple | None = None
