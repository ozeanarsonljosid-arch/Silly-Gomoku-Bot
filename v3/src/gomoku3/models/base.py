"""models/base.py —— 模型协议。

唯一职责：定义"模型"是什么。
一个模型 = evaluate(board, player, moves) -> list[float]。
它不下棋、不搜索、不管回合制。
"""

from typing import Protocol, Sequence

import gomoku3.env.board as board


class Model(Protocol):
    name: str

    def evaluate(self, board, player: int, moves: Sequence[tuple[int, int]]) -> list[float]:
        """返回与 moves 等长的分数（越大越好）。"""
        ...
