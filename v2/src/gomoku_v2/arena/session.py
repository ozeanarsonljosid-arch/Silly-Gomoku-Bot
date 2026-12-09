"""一局"人机对弈"的会话（不涉及 HTTP）。

服务端将来只做两件事：持有 Session、把请求转给它。
这样逻辑可以脱离网络单独测试。

S29：服务器自己记时。人类这一步太久，就不接受落子，直接判负。
"""

import threading
import time

from gomoku_v2.arena.play import step
from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.core.result import is_over
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.core.view import describe

DEFAULT_LIMIT = 30.0


class Session:
    """人执一方，bot 执另一方。"""

    def __init__(self, bot, human_color: int = BLACK, move_limit: float = DEFAULT_LIMIT) -> None:
        if human_color not in (BLACK, WHITE):
            raise ValueError("human_color 必须是 BLACK 或 WHITE")
        self.bot = bot
        # 一把锁：GET 快照与 POST 落子互斥，
        # 避免倒计时归零触发的 GET 在落子处理中途把 timed_out 置上。
        self.lock = threading.RLock()
        self.human_color = human_color
        self.move_limit = move_limit
        self.timed_out = None
        self.position = new_game()
        self.moves = []
        self.turn_started = time.monotonic()
        if self.position.turn != human_color:
            self._bot_move()

    # ---------- 计时 ----------
    def remain(self) -> float:
        """这一步还剩几秒（不是人类的回合就返回满额）。"""
        if self.position.turn != self.human_color or is_over(self.position):
            return self.move_limit
        spent = time.monotonic() - self.turn_started
        return max(0.0, round(self.move_limit - spent, 2))

    def _expire_if_needed(self) -> None:
        if self.timed_out or is_over(self.position):
            return
        if self.position.turn == self.human_color and self.remain() <= 0:
            self.timed_out = "human"

    def _result_status(self, status: str) -> str:
        if self.timed_out == "human":
            return "white_win" if self.human_color == BLACK else "black_win"
        return status

    # ---------- 对外 ----------
    def snapshot(self) -> dict:
        self._expire_if_needed()
        data = describe(self.position)
        data["status"] = self._result_status(data["status"])
        data["human_color"] = self.human_color
        data["remain"] = self.remain()
        data["timed_out"] = self.timed_out
        return data

    def human_move(self, move) -> dict:
        self._expire_if_needed()
        if self.timed_out:
            return self.snapshot()
        if is_over(self.position):
            raise ValueError("这一局已经结束了")
        if self.position.turn != self.human_color:
            raise ValueError("还没轮到你")

        self.position = play(self.position, tuple(move))
        self.moves.append(tuple(move))
        self.turn_started = time.monotonic()
        if not is_over(self.position):
            self._bot_move()
        return self.snapshot()

    def _bot_move(self) -> None:
        self.position = step(self.position, self.bot, self.bot)
        self.moves.append(self.position.last_move)
        self.turn_started = time.monotonic()
