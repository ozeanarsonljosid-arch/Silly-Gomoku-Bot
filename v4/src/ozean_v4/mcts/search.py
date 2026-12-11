"""MCTS：PUCT 选择、扩展、回传、访问分布 π。

本模块不依赖 torch：
  它只要求外部提供一个 evaluator(position) -> (logits, value)。

evaluator 的约定（一定要一致）：
  · logits：长度 225 的序列，按 row * 15 + col 排列；
            还没 mask、还没 softmax。
  · value ：一个浮点数，范围约 -1 ~ +1，
            视角是“position 当前行棋方”。
  · 终局不调用 evaluator：搜索自己用 terminal_value 处理。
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

# evaluator 的类型别名：
#   输入一个 Position；
#   返回 (225 个 logits, 一个 value)。
Evaluator = Callable[[Position], tuple[Sequence[float], float]]


def terminal_value(position: Position) -> float:
    """终局价值：从“当前行棋方”视角看，这局已经输了/和了。

    为什么是 -1：
      进入终局前，是上一手把五连下出来的；
      现在轮到“当前行棋方”，但它已经无法再落子（游戏结束），
      所以对当前行棋方来说，结果是输（-1）。

    和棋（棋盘满且没人五连）返回 0。
    """
    if winner(position) is not None:
        return -1.0
    return 0.0


def backup(node: Node, value: float) -> None:
    """把一次模拟的 value 沿路径回传。

    参数：
      node  : 刚被评估/终局的叶子节点；
      value : 这个叶子“当前行棋方”视角的价值。

    步骤：
      从叶子往上走：
        · 当前节点 visits +1；
        · 当前节点 value_sum += value；
        · 走到父节点时，行棋方换人，所以 value 取负；
        · 直到根节点（parent=None）结束。

    例：
      叶子（黑走）value=+0.8
      父（白走）加 -0.8
      祖父（黑走）加 +0.8
    """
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
        """初始化搜索器。

        参数：
          evaluator         : 见模块开头约定；
          simulations       : 每次 search() 要模拟多少次；
          c_puct            : PUCT 里探索项的系数，越大越爱探索；
          dirichlet_alpha   : 根节点噪声的 Dirichlet 参数；
          dirichlet_epsilon : 根节点噪声混合比例；
          rng               : 随机数生成器，测试时传固定种子。
        """
        if simulations < 1:
            raise ValueError("simulations 必须 >= 1")

        self.evaluator = evaluator
        self.simulations = simulations
        self.c_puct = c_puct
        self.dirichlet_alpha = dirichlet_alpha
        self.dirichlet_epsilon = dirichlet_epsilon
        self.rng = rng or random.Random()

        # 最近一次搜索的根节点；调试/可视化时可以用。
        self.last_root: Node | None = None

    def search(
        self,
        position: Position,
        *,
        add_noise: bool = False,
        temperature: float = 0.0,
    ) -> tuple[tuple, list[float]]:
        """从 position 搜索，返回 (落子, π)。

        参数：
          position    : 当前局面（必须还没结束）；
          add_noise   : 是否给根节点先验加 Dirichlet 噪声（自博弈用）；
          temperature : 0 → 取访问次数最多的一步；
                        >0 → 按访问分布 π^(1/T) 采样。

        返回：
          move : (row, col)；
          pi   : 长度 225 的访问分布，非法格为 0，总和为 1。
        """
        # 终局没有“下一步”，直接报错，避免调用方拿到无意义结果。
        if is_over(position):
            raise ValueError("终局局面不能搜索")

        # 根节点：prior 固定为 1，没有父节点。
        root = Node(position, prior=1.0)
        self.last_root = root

        # 重复 simulations 次“选择 → 扩展/终局 → 回传”。
        for _ in range(self.simulations):
            node = root

            # ① 选择：
            #    只要节点已展开且有子节点，就按 PUCT 往下走。
            #    走到“没展开”的节点，或走到终局，就停下。
            while node.is_expanded and node.children:
                node = self._select_child(node)

            # ② 扩展或终局：
            #    终局不再调用网络；否则调用网络、创建子节点。
            if is_over(node.position):
                value = terminal_value(node.position)
            else:
                # 根节点才加 Dirichlet 噪声；更深的节点不加。
                value = self._expand(node, add_noise=add_noise and node is root)

            # ③ 回传：从叶子开始，把 value 往上传。
            backup(node, value)

        # ④ 把根节点的访问次数变成 π，再按温度选一步。
        pi = self._visit_pi(root)
        move = self._choose(pi, temperature)
        return move, pi

    def _select_child(self, node: Node) -> Node:
        """从 node 的子节点里选一个 PUCT 分数最高的。

        PUCT 公式：
          score = Q_parent_view + c_puct * P * sqrt(N_parent) / (1 + N_child)

        其中：
          Q_parent_view = -child.q
            因为 child.q 是 child 行棋方视角；
            对 parent 来说，要取负。
          P             = child.prior，父节点给的先验；
          N_parent      = node.visits；
          N_child       = child.visits。
        """
        # 父节点访问次数的平方根；第一次扩展时 node.visits 可能为 0，
        # 用 max(...,1) 避免 sqrt(0) 让探索项全为 0。
        sqrt_parent = math.sqrt(max(node.visits, 1))
        best_child = None
        best_score = -float("inf")

        for child in node.children.values():
            # child.q 是 child 行棋方视角；
            # 对 parent 来说，child 的好就是 parent 的坏，所以取负。
            q = -child.q

            # 探索项：先验越大、child 访问越少、parent 访问越多，探索项越大。
            u = self.c_puct * child.prior * sqrt_parent / (1 + child.visits)

            score = q + u
            if score > best_score:
                best_score = score
                best_child = child

        # 调用方保证有 children；这里断言防御编程错误。
        assert best_child is not None
        return best_child

    def _expand(self, node: Node, *, add_noise: bool) -> float:
        """展开一个叶子：调用网络，给所有合法点建子节点。

        返回：
          网络给的 value（当前行棋方视角），供 backup 使用。

        步骤：
          1. 取所有合法点；
          2. 调用 evaluator 得到 225 个 logits 和 value；
          3. 只取合法点的 logits，做 mask + softmax，得到先验 P；
          4. 可选：根节点加 Dirichlet 噪声；
          5. 为每个合法点创建一个子节点。
        """
        legal = legal_moves(node.position)

        # 没有合法点：棋盘满了，这局是和棋；标记已展开，返回 0。
        if not legal:
            node.is_expanded = True
            return 0.0

        # evaluator 必须返回 225 个 logits；否则调用方实现有 bug。
        logits, value = self.evaluator(node.position)
        if len(logits) != SIZE * SIZE:
            raise ValueError(f"logits 长度应为 {SIZE * SIZE}，实际 {len(logits)}")

        # mask：只保留合法点的 logits。
        # 非法点的 logits 直接不参与 softmax，相当于概率 0。
        values = [float(logits[row * SIZE + col]) for row, col in legal]

        # softmax 的数值稳定写法：先减去最大值，再 exp，
        # 避免 exp(很大的数) 溢出。
        maximum = max(values)
        weights = [math.exp(v - maximum) for v in values]
        total = sum(weights)
        priors = [w / total for w in weights]

        # 自博弈时，给根节点的先验加一点 Dirichlet 噪声，
        # 防止每局都走同一条最可能的路线。
        if add_noise:
            noise = _dirichlet(self.rng, self.dirichlet_alpha, len(legal))
            priors = [
                (1.0 - self.dirichlet_epsilon) * p + self.dirichlet_epsilon * n
                for p, n in zip(priors, noise)
            ]

        # 为每个合法点建子节点：
        #   · position 用 play() 生成新局面（不可变）；
        #   · parent 指回当前节点；
        #   · prior 是该点的 softmax 概率。
        for move, prior in zip(legal, priors):
            node.children[move] = Node(
                play(node.position, move),
                parent=node,
                prior=prior,
            )

        node.is_expanded = True
        return float(value)

    def _visit_pi(self, root: Node) -> list[float]:
        """把根节点子节点的访问次数归一化成 π。

        返回长度 225 的数组：
          · 合法点：访问次数 / 总访问次数；
          · 其他格子：0。

        特殊情况：
          如果只模拟了 1 次，根节点刚展开，子节点访问次数全为 0；
          这时退化成“合法点均匀分布”，保证调用方能拿到一步。
        """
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
        """根据 π 和温度选一个落子。

        temperature <= 0：
          直接取 π 最大的合法点（确定、可复现）。
        temperature > 0：
          按 π^(1/T) 重新加权后采样；
          T 越大越随机，T 越小越接近 argmax。
        """
        # 只考虑 π > 0 的点，天然就是合法点。
        legal = [
            (row, col)
            for row in range(SIZE)
            for col in range(SIZE)
            if pi[row * SIZE + col] > 0
        ]
        if not legal:
            raise ValueError("π 全为 0，无法落子")

        if temperature <= 1e-6:
            # 确定模式：取访问次数最多的点。
            return max(legal, key=lambda move: pi[move[0] * SIZE + move[1]])

        # 随机模式：π^(1/T) 作为权重。
        weights = [pi[row * SIZE + col] ** (1.0 / temperature) for row, col in legal]
        return self.rng.choices(legal, weights=weights, k=1)[0]


def _dirichlet(rng: random.Random, alpha: float, size: int) -> list[float]:
    """生成一个长度为 size 的 Dirichlet 噪声向量。

    原理：
      Dirichlet 可以由若干 Gamma(alpha, 1) 归一化得到。
      Python 的 random.gammavariate(alpha, 1.0) 正好能生成 Gamma 样本。

    参数：
      alpha : 越小越稀疏（少数几个点噪声大）；常用 0.3；
      size  : 合法点个数。

    返回：
      长度 size、总和为 1 的列表。
    """
    samples = [rng.gammavariate(alpha, 1.0) for _ in range(size)]
    total = sum(samples)

    # 理论上 total > 0；防御性处理极端情况。
    if total <= 0:
        return [1.0 / size] * size
    return [sample / total for sample in samples]
