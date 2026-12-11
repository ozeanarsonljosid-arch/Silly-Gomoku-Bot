"""MCTS 节点：局面、先验、访问统计、子节点。

一个 Node 代表搜索树里的一个“局面”。
它不保存棋盘副本之外的任何规则，只保存搜索需要的统计量：

  position  : 这个节点对应的局面（rules 层的 frozen Position）；
  parent    : 父节点，根节点为 None；
  prior     : 父节点给这个节点的先验概率 P（根节点固定为 1）；
  visits    : 这个节点被访问了多少次 N；
  value_sum : 所有回传值之和 W（从“这个节点的行棋方”视角）；
  children  : {move: Node}，这个节点展开后的子节点；
  is_expanded : 是否已经调用过网络/创建过子节点。
"""

from __future__ import annotations

from ozean_v4.env.board import Position


class Node:
    """搜索树节点。"""

    # __slots__ 限制实例只能有这几个属性：
    #   · 防止拼错属性名；
    #   · 少一点内存开销（搜索会建很多节点）。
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
        """创建一个节点。

        参数：
          position : 这个节点对应的局面；
          parent   : 父节点，根节点传 None；
          prior    : 父节点给的先验 P；根节点默认 1.0。
        """
        self.position = position
        self.parent = parent
        self.prior = prior

        # 访问次数 N：每有一条模拟路径经过这个节点，就 +1。
        self.visits = 0

        # 回传值总和 W：每经过一次，就把“这个节点行棋方视角”的 value 加进来。
        self.value_sum = 0.0

        # 子节点字典：key 是 move=(row,col)，value 是 Node。
        # 只有展开过的节点才有 children。
        self.children: dict[tuple, Node] = {}

        # 是否展开过：
        #   False → 还没调用网络，不知道 P/value；
        #   True  → 已经有 children（或确认无合法点/终局）。
        self.is_expanded = False

    @property
    def q(self) -> float:
        """平均价值 Q = W / N。

        注意视角：
          Q 是“这个节点的行棋方”视角；
          父节点在 PUCT 里用它时，需要取负号。
        """
        return self.value_sum / self.visits if self.visits else 0.0

    def __repr__(self) -> str:
        """调试用：打印上一手、先验、访问次数、Q。"""
        return (
            f"Node(last={self.position.last_move}, prior={self.prior:.3f}, "
            f"N={self.visits}, Q={self.q:.3f})"
        )
