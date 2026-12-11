"""MCTS：PUCT 选择、扩展、回传、访问分布 π。

本模块不依赖 torch：它只要求一个 evaluator(position) -> (logits, value)，
logits 长度 225（按 row * 15 + col 排列），value 是当前行棋方视角。
"""

from __future__ import annotations

import math
import random
from typing import Callable, Sequence

from ozean_v4.env.board import (
    SIZE,
    Position,
    is_over,
    legal_moves,
    play,
    winner,
)
from ozean_v4.mcts.node import Node

Evaluator = Callable[[Position], tuple[Sequence[float], float]]


def terminal_value(position: Position) -> float:
    """终局价值：轮到谁走，谁就输了；和棋 0。"""
    if winner(position) is not None:
        return -1.0
    return 0.0


def backup(node: Node, value: float) -> None:
    """把 value 沿路径回传；每上一层取负。"""
    while node is not None:
        node.visits += 1
        node.value_sum += value
        value = -value
        node = node.parent


class MCTS:
    """PUCT 搜索器。"""

    def __init__(
        self,
        evaluator: Evaluator,
        *,
        simulations: int = 100,
        c_puct: float = 1.5,
        dirichlet_alpha: float = 0.3,
        dirichlet_epsilon: float = 0.25,
        rng: random.Random | None = None,
    ) -> None:
        if simulations < 1:
            raise ValueError("simulations 必须 >= 1")
        self.evaluator = evaluator
        self.simulations = simulations
        self.c_puct = c_puct
        self.dirichlet_alpha = dirichlet_alpha
        self.dirichlet_epsilon = dirichlet_epsilon
        self.rng = rng or random.Random()
        self.last_root: Node | None = None

    def search(
        self,
        position: Position,
        *,
        add_noise: bool = False,
        temperature: float = 0.0,
    ) -> tuple[tuple, list[float]]:
        """返回 (落子, π)；π 是长度 225 的访问分布。"""
        if is_over(position):
            raise ValueError("终局局面不能搜索")

        root = Node(position, prior=1.0)
        self.last_root = root

        for _ in range(self.simulations):
            node = root
            while node.is_expanded and node.children:
                node = self._select_child(node)

            if is_over(node.position):
                value = terminal_value(node.position)
            else:
                value = self._expand(node, add_noise=add_noise and node is root)

            backup(node, value)

        pi = self._visit_pi(root)
        move = self._choose(pi, temperature)
        return move, pi

    def _select_child(self, node: Node) -> Node:
        sqrt_parent = math.sqrt(max(node.visits, 1))
        best_child = None
        best_score = -float("inf")

        for child in node.children.values():
            # child.q 是 child 的行棋方视角；对 parent 来说要取负
            q = -child.q
            u = self.c_puct * child.prior * sqrt_parent / (1 + child.visits)
            score = q + u
            if score > best_score:
                best_score = score
                best_child = child

        assert best_child is not None
        return best_child

    def _expand(self, node: Node, *, add_noise: bool) -> float:
        legal = legal_moves(node.position)
        if not legal:
            node.is_expanded = True
            return 0.0

        logits, value = self.evaluator(node.position)
        if len(logits) != SIZE * SIZE:
            raise ValueError(f"logits 长度应为 {SIZE * SIZE}，实际 {len(logits)}")

        values = [float(logits[row * SIZE + col]) for row, col in legal]
        maximum = max(values)
        weights = [math.exp(v - maximum) for v in values]
        total = sum(weights)
        priors = [w / total for w in weights]

        if add_noise:
            noise = _dirichlet(self.rng, self.dirichlet_alpha, len(legal))
            priors = [
                (1.0 - self.dirichlet_epsilon) * p + self.dirichlet_epsilon * n
                for p, n in zip(priors, noise)
            ]

        for move, prior in zip(legal, priors):
            node.children[move] = Node(
                play(node.position, move),
                parent=node,
                prior=prior,
            )

        node.is_expanded = True
        return float(value)

    def _visit_pi(self, root: Node) -> list[float]:
        pi = [0.0] * (SIZE * SIZE)
        total = sum(child.visits for child in root.children.values())
        if total == 0:
            legal = legal_moves(root.position)
            share = 1.0 / len(legal) if legal else 0.0
            for row, col in legal:
                pi[row * SIZE + col] = share
            return pi

        for move, child in root.children.items():
            row, col = move
            pi[row * SIZE + col] = child.visits / total
        return pi

    def _choose(self, pi: list[float], temperature: float) -> tuple:
        legal = [
            (row, col)
            for row in range(SIZE)
            for col in range(SIZE)
            if pi[row * SIZE + col] > 0
        ]
        if not legal:
            raise ValueError("π 全为 0，无法落子")
        if temperature <= 1e-6:
            return max(legal, key=lambda move: pi[move[0] * SIZE + move[1]])

        weights = [pi[row * SIZE + col] ** (1.0 / temperature) for row, col in legal]
        return self.rng.choices(legal, weights=weights, k=1)[0]


def _dirichlet(rng: random.Random, alpha: float, size: int) -> list[float]:
    samples = [rng.gammavariate(alpha, 1.0) for _ in range(size)]
    total = sum(samples)
    if total <= 0:
        return [1.0 / size] * size
    return [sample / total for sample in samples]
