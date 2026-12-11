"""players/random.py —— 随机玩家。

唯一职责：从候选里等概率挑一个。
没有模型——这是 Player 协议的第二个实现。
"""

import random

from gomoku3.env.candidates import candidates
from gomoku3.engine.decode import uniform


class RandomPlayer:
    name = "random"

    def __init__(self, rng=None) -> None:
        self._rng = rng if rng is not None else random.Random()

    def choose(self, position):
        moves = candidates(position.board, 3)
        return uniform(moves, self._rng)
