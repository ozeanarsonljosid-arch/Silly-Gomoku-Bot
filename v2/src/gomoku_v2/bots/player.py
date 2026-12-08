"""下棋者的接口。

约定三件事（见 docs/modules.html）：
    输入   一个 Position（只读）
    输出   一个合法落点 (row, col)
    可以很慢——人类玩家会卡住等点击
"""

from gomoku_v2.core.position import Position


class Player:
    """所有下棋者的父类。只规定一件事：看到局面，给出落点。"""

    name: str = "player"

    def choose(self, position: Position) -> tuple[int, int]:
        raise NotImplementedError("具体玩家必须实现 choose()")
