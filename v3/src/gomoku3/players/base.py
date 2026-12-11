"""players/base.py —— 玩家协议。

唯一职责：定义"玩家"是什么。
一个玩家 = choose(position) -> move。
游戏循环只认这个协议，不关心它背后有没有模型。
"""

from typing import Protocol


class Player(Protocol):
    name: str

    def choose(self, position) -> tuple[int, int]:
        ...
