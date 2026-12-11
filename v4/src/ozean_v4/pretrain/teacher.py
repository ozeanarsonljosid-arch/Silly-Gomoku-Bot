"""把 v3 的线性模型 + 搜索包装成“老师”，给 v4 生成 policy 标签。

这是跨版本适配层：
  · v4 的棋盘 → v3 的 Position；
  · v3 搜索返回根节点候选分值；
  · 分值做 softmax → 长度 225 的 teacher π。

为什么允许 import v3：
  用户明确选择“直接读 v3 拿完整分值”（1A）；
  这只是离线生成标签，不影响 v4 的运行时代码。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]      # gomoku-dp/
V3_SRC = ROOT / "v3" / "src"
if str(V3_SRC) not in sys.path:
    sys.path.insert(0, str(V3_SRC))

from gomoku3.engine.search import search as v3_search          # noqa: E402
from gomoku3.env.board import Position as V3Position          # noqa: E402
from gomoku3.env.candidates import candidates as v3_candidates  # noqa: E402
from gomoku3.models.linear.model import LinearModel as V3LinearModel  # noqa: E402

from ozean_v4.env.board import SIZE  # noqa: E402


def teacher_policy(values: list[float], sharpness: float = 2.0) -> list[float]:
    """把老师根节点的原始分值变成概率。

    参数：
      values    : 每个候选的搜索分值；
      sharpness : 放大系数；越大越接近 one-hot。

    做法：
      先按最大绝对值缩放，再乘 sharpness，
      最后 softmax，避免 ±1e6 的终局分直接溢出。
    """
    if not values:
        raise ValueError("values 不能为空")

    scale = max(abs(value) for value in values)
    if scale <= 1e-12:
        return [1.0 / len(values)] * len(values)

    scaled = [value / scale * sharpness for value in values]
    maximum = max(scaled)
    exps = [math.exp(value - maximum) for value in scaled]
    total = sum(exps)
    return [value / total for value in exps]


class V3Teacher:
    """用 v3 的 64 维线性模型 + 搜索给局面打分。"""

    def __init__(
        self,
        *,
        budget_ms: int = 200,
        max_depth: int = 4,
        top_k: int = 12,
        radius: int = 3,
        sharpness: float = 2.0,
    ) -> None:
        self.model = V3LinearModel()
        self.budget_ms = budget_ms
        self.max_depth = max_depth
        self.top_k = top_k
        self.radius = radius
        self.sharpness = sharpness

    def label(self, position) -> list[float]:
        """给一个 v4 Position 生成 225 维 teacher π。"""
        v3_position = V3Position(
            board=position.board,
            turn=position.turn,
            last_move=position.last_move,
        )
        moves = v3_candidates(v3_position.board, self.radius)

        _best_move, _best_value, values, _depth = v3_search(
            v3_position,
            self.model,
            moves,
            budget_ms=self.budget_ms,
            max_depth=self.max_depth,
            top_k=self.top_k,
            radius=self.radius,
            use_tt=True,
        )

        # 极短预算下，搜索可能在第一层就超时，values 为空；
        # 退回静态评估，保证老师总能给一个标签。
        if not values:
            scores = self.model.evaluate(v3_position.board, v3_position.turn, moves)
            values = list(zip(moves, scores))

        # 搜出来的候选分值 → softmax；其余合法点保持 0。
        probabilities = teacher_policy(
            [value for _, value in values],
            sharpness=self.sharpness,
        )
        pi = [0.0] * (SIZE * SIZE)
        for (move, _), probability in zip(values, probabilities):
            row, col = move
            pi[row * SIZE + col] = probability

        # 防御性归一化：极端情况下 values 可能为空。
        total = sum(pi)
        if total <= 0:
            fallback = 1.0 / len(moves)
            legal = set(moves)
            return [
                fallback if (row, col) in legal else 0.0
                for row in range(SIZE)
                for col in range(SIZE)
            ]

        return [value / total for value in pi]
