"""玩家层：MCTS 玩家和随机玩家。

两个玩家都遵循同一个最小接口：
  choose(position) -> 落子
  choose_with_pi(position, ...) -> (落子, π)

MCTSPlayer 用搜索；
RandomPlayer 从合法点里随机挑，专门用于评估基线。
"""

import random
from typing import Protocol

from ozean_v4.env.board import SIZE, Position, legal_moves
from ozean_v4.guard import guard_pi, tactical_move
from ozean_v4.mcts.search import MCTS, Evaluator
from ozean_v4.vcf import VCFSolver
from ozean_v4.vct import vct_move


class Player(Protocol):
    """自博弈/评估需要的最小玩家接口。"""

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
        dirichlet_alpha: float = 0.3,
        dirichlet_epsilon: float = 0.25,
        temperature: float = 0.0,
        add_noise: bool = False,
        use_guard: bool = True,
        use_vcf: bool = False,
        use_vct: bool = False,
        vcf_time_ms: int = 200,
        vcf_depth: int = 8,
        rng=None,
    ) -> None:
        """初始化玩家。

        参数：
          evaluator   : MCTS 用的评估函数；
          simulations : 每步搜索模拟次数；
          c_puct      : 探索系数；
          dirichlet_alpha   : 根节点噪声的 Dirichlet 参数；
          dirichlet_epsilon : 根节点噪声混合比例；
          temperature : 默认落子温度；
          add_noise   : 默认是否加根噪声（自博弈打开）；
          use_guard   : 是否先走战术护栏（立刻成五/必须堵五）；
          use_vcf     : 是否在 MCTS 前做连续冲四求解；
          use_vct     : 是否在 MCTS 前做最小版双威胁检测；
          vcf_time_ms : VCF 时间预算；
          vcf_depth   : VCF 最大深度；
          rng         : 随机源，测试可传固定种子。
        """
        self.temperature = temperature
        self.add_noise = add_noise
        self.use_guard = use_guard
        self.use_vcf = use_vcf
        self.use_vct = use_vct
        self._vcf = VCFSolver(max_depth=vcf_depth, time_limit_ms=vcf_time_ms)
        self._mcts = MCTS(
            evaluator,
            simulations=simulations,
            c_puct=c_puct,
            dirichlet_alpha=dirichlet_alpha,
            dirichlet_epsilon=dirichlet_epsilon,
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
        # 护栏优先：能立刻赢/必须堵时，不浪费搜索预算。
        # 这是产品层，不是 MCTS 本身；关掉 use_guard 就是裸 MCTS。
        if self.use_guard:
            forced = tactical_move(position)
            if forced is not None:
                return forced, guard_pi(forced)

        if self.use_vcf:
            forced = self._vcf.find_move(position)
            if forced is not None:
                return forced, guard_pi(forced)

        if self.use_vct:
            forced = vct_move(position)
            if forced is not None:
                return forced, guard_pi(forced)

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


class RandomPlayer:
    """从合法点里随机选一步的玩家。

    用途：
      · P5 评估的基线；
      · 测试里当“不思考的对手”。

    它不调用网络，也没有 π 的真实含义；
    choose_with_pi 返回一个 one-hot π，只是为了满足接口。
    """

    def __init__(self, rng=None) -> None:
        """参数 rng 控制随机性；传入固定种子可复现。"""
        self.rng = rng or random.Random()

    def choose(self, position: Position) -> tuple:
        """从当前所有合法点里随机选一个。"""
        moves = legal_moves(position)
        if not moves:
            raise ValueError("没有合法落点")
        return tuple(self.rng.choice(moves))

    def choose_with_pi(
        self,
        position: Position,
        *,
        add_noise: bool = False,
        temperature: float = 0.0,
    ) -> tuple[tuple, list[float]]:
        """返回随机落子 + 一个 one-hot π（只为接口兼容）。"""
        move = self.choose(position)
        pi = [0.0] * (SIZE * SIZE)
        pi[move[0] * SIZE + move[1]] = 1.0
        return move, pi
