"""MCTS 节点：局面、先验、访问统计、子节点。"""

from __future__ import annotations

from ozean_v4.env.board import Position


class Node:
    """搜索树里的一个节点。"""

    __slots__ = (
        "position",
        "parent",
        "prior",
        "visits",
        "value_sum",
        "children",
        "is_expanded",
    )

    def __init__(
        self,
        position: Position,
        *,
        parent: "Node | None" = None,
        prior: float = 1.0,
    ) -> None:
        self.position = position
        self.parent = parent
        self.prior = prior
        self.visits = 0
        self.value_sum = 0.0
        self.children: dict[tuple, Node] = {}
        self.is_expanded = False

    @property
    def q(self) -> float:
        """这个节点被回传值的平均（当前行棋方视角）。"""
        return self.value_sum / self.visits if self.visits else 0.0

    def __repr__(self) -> str:
        return (
            f"Node(last={self.position.last_move}, prior={self.prior:.3f}, "
            f"N={self.visits}, Q={self.q:.3f})"
        )
