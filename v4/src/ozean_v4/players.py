"""玩家层：把 MCTS 包装成“能选一步”的对象。

Player 协议：
  任何实现了 choose_with_pi(position, ...) 的对象都可以当玩家；
  自博弈只需要这个接口，不关心它内部是 MCTS、随机还是脚本。

MCTSPlayer：
  内部持有 MCTS 搜索器；
  choose() 只返回落子；
  choose_with_pi() 同时返回 π，自博弈训练需要它。
"""

from typing import Protocol

from ozean_v4.env.board import Position
from ozean_v4.mcts.search import MCTS, Evaluator


class Player(Protocol):
    """自博弈需要的最小玩家接口。"""

    def choose_with_pi(
        self,
        position: Position,
        *,
        add_noise: bool = False,
        temperature: float = 0.0,
    ) -> tuple[tuple, list[float]]:
        """返回 (落子, π)。"""
        ...


class MCTSPlayer:
    """用 MCTS 选步的玩家。"""

    def __init__(
        self,
        evaluator: Evaluator,
        *,
        simulations: int = 100,
        c_puct: float = 1.5,
        temperature: float = 0.0,
        add_noise: bool = False,
        rng=None,
    ) -> None:
        """初始化玩家。

        参数：
          evaluator   : MCTS 用的评估函数；
          simulations : 每步搜索模拟次数；
          c_puct      : 探索系数；
          temperature : 默认落子温度；
          add_noise   : 默认是否加根噪声（自博弈打开）；
          rng         : 随机源，测试可传固定种子。
        """
        self.temperature = temperature
        self.add_noise = add_noise
        self._mcts = MCTS(
            evaluator,
            simulations=simulations,
            c_puct=c_puct,
            rng=rng,
        )

    def choose_with_pi(
        self,
        position: Position,
        *,
        add_noise: bool | None = None,
        temperature: float | None = None,
    ) -> tuple[tuple, list[float]]:
        """搜索一步，返回 (落子, π)。

        add_noise / temperature 传 None 时使用构造时的默认值；
        自博弈会显式传 add_noise=True, temperature=1.0。
        """
        noise = self.add_noise if add_noise is None else add_noise
        temp = self.temperature if temperature is None else temperature
        return self._mcts.search(
            position,
            add_noise=noise,
            temperature=temp,
        )

    def choose(self, position: Position) -> tuple:
        """只要落子，不要 π（网页/评估用）。"""
        move, _ = self.choose_with_pi(position)
        return move
