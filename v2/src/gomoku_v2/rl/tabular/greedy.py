"""ε-greedy 选点：以 ε 的概率随机走，否则走 Q 值最高的一步。

只负责"选哪个落点"，不负责学习、不负责落子。
"""

import random

from gomoku_v2.rl.tabular.board3 import legal_moves, key
from gomoku_v2.rl.tabular.qtable import QTable

DEFAULT_EPSILON = 0.2


def move_key(board: tuple, index: int) -> str:
    """Q 表的完整键：棋盘 9 字符 + 竖线 + 落点。"""
    return f"{key(board)}|{index}"


def best_moves(board: tuple, table: QTable, moves: list[int]) -> list[int]:
    """Q 值最高的落点（可能并列多个）。"""
    best_value = None
    chosen = []
    for index in moves:
        value = table.get(move_key(board, index))
        if best_value is None or value > best_value:
            best_value = value
            chosen = [index]
        elif value == best_value:
            chosen.append(index)
    return chosen


def choose(board: tuple, table: QTable, rng: random.Random,
           epsilon: float = DEFAULT_EPSILON) -> tuple[int, bool]:
    """返回 (落点, 这一步是不是探索)。

    先掷一次骰子决定走"随机"还是"贪心"；
    贪心时若有多个同分落点，也在其中随机挑，避免永远走同一格。
    """
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError(f"epsilon 必须在 0..1 之间: {epsilon}")

    moves = legal_moves(board)
    if not moves:
        raise ValueError("没有可以落子的位置")

    if rng.random() < epsilon:
        return rng.choice(moves), True
    return rng.choice(best_moves(board, table, moves)), False
