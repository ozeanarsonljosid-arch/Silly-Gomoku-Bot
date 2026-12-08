"""一局"人机对弈"的会话（不涉及 HTTP）。

服务端将来只做两件事：持有 Session、把请求转给它。
这样逻辑可以脱离网络单独测试。
"""

from gomoku_v2.arena.play import step
from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.core.result import is_over
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.core.view import describe


class Session:
    """人执一方，bot 执另一方。"""

    def __init__(self, bot, human_color: int = BLACK) -> None:
        if human_color not in (BLACK, WHITE):
            raise ValueError("human_color 必须是 BLACK 或 WHITE")
        self.bot = bot
        self.human_color = human_color
        self.position = new_game()
        self.moves = []
        if self.position.turn != human_color:
            self._bot_move()

    def snapshot(self) -> dict:
        """给前端的当前状态。"""
        data = describe(self.position)
        data["human_color"] = self.human_color
        return data

    def human_move(self, move) -> dict:
        """人类落一子；如果没结束，bot 立刻回一手。"""
        if is_over(self.position):
            raise ValueError("这一局已经结束了")
        if self.position.turn != self.human_color:
            raise ValueError("还没轮到你")

        self.position = play(self.position, tuple(move))
        self.moves.append(tuple(move))
        if not is_over(self.position):
            self._bot_move()
        return self.snapshot()

    def _bot_move(self) -> None:
        self.position = step(self.position, self.bot, self.bot)
        self.moves.append(self.position.last_move)
