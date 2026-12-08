"""把 v1 的搜索包装成 v2 的 Player。

约定（见 docs/modules.html）：输入 Position，输出 (row, col)。
引擎本体一行不改——用 v1 冻结版当"天花板标尺"。
"""

from gomoku_v2.bots.player import Player
from gomoku_v2.bots.v1_bridge import Searcher, to_v1
from gomoku_v2.core.position import Position


class SearchPlayer(Player):
    """v1 引擎：negamax + α-β + 残局精确解。"""

    name = "v1"

    def __init__(self, time_limit_ms: int | None = 1000, depth: int = 2,
                 max_depth: int = 4) -> None:
        self.searcher = Searcher(
            depth=depth,
            time_limit_ms=time_limit_ms,
            max_depth=max_depth,
        )

    def choose(self, position: Position) -> tuple[int, int]:
        result = self.searcher.choose(to_v1(position))
        row, col = result["row"], result["col"]
        if row is None or col is None:
            raise ValueError("v1 引擎没有返回落点（没有空位？）")
        return row, col
