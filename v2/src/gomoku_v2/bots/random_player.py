"""随机玩家：从合法点里随便挑一个。"""

import random

from gomoku_v2.bots.player import Player
from gomoku_v2.core.position import Position
from gomoku_v2.core.rules import legal_moves


class RandomPlayer(Player):
    """地板标尺：能赢它，说明至少学会了规则。"""

    name = "random"

    def __init__(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)

    def choose(self, position: Position) -> tuple[int, int]:
        moves = legal_moves(position)
        if not moves:
            raise ValueError("没有可以落子的点了")
        return self._rng.choice(moves)
