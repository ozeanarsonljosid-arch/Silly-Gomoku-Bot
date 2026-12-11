"""players/agent.py —— 模型 + 打法 = 玩家。

唯一职责：把 Model 和 engine（护栏/搜索/抽样）组合起来。
这是唯一同时认识 Model 和 engine 的文件。
"""

import random

from gomoku3.engine import decode, guard, search
from gomoku3.env.candidates import candidates


class Agent:
    name = "agent"

    def __init__(self, model, strategy: str = "greedy", *,
                 budget_ms: int = 1000, max_depth: int = 5,
                 top_k: int = 8, search_radius: int = 2,
                 use_guard: bool = True, use_tt: bool = True,
                 sample_search: bool = False, rng=None) -> None:
        if strategy not in ("greedy", "sample", "search"):
            raise ValueError(f"未知 strategy: {strategy}")
        self.model = model
        self.strategy = strategy
        self.budget_ms = budget_ms
        self.max_depth = max_depth
        self.top_k = top_k
        self.search_radius = search_radius
        self.use_guard = use_guard
        self.use_tt = use_tt
        self.sample_search = sample_search
        self._rng = rng if rng is not None else random.Random()
        self.last_depth = 0

    def choose(self, position):
        moves = candidates(position.board, 3)

        if self.use_guard:
            forced = guard.forced_move(position, moves)
            if forced is not None:
                return forced

        ply = self._our_ply(position)

        if self.strategy in ("greedy", "sample"):
            scores = self.model.evaluate(position.board, position.turn, moves)
            if self.strategy == "greedy":
                return decode.greedy(moves, scores)
            delta, temperature = decode.anneal(ply)
            return decode.sample_relative(moves, scores, delta, temperature, self._rng)

        move, _, values, depth = search.search(
            position, self.model, moves,
            budget_ms=self.budget_ms, max_depth=self.max_depth,
            top_k=self.top_k, radius=self.search_radius, use_tt=self.use_tt)
        self.last_depth = depth
        if not self.sample_search:
            return tuple(move)
        delta, temperature = decode.anneal(ply)
        return decode.sample_relative([m for m, _ in values], [v for _, v in values],
                                      delta, temperature, self._rng)

    @staticmethod
    def _our_ply(position):
        return sum(1 for row in position.board for cell in row if cell == position.turn)
