"""一局棋的状态与规则（第一阶段只做最必要的部分）。

刻意很小：只管"能不能落子"和"轮到谁"。
胜负判定、五连检测留给第 2 关——那时会有专门的测试盯它。
"""

import random

SIZE = 15

EMPTY = 0
BLACK = 1
WHITE = 2


class IllegalMove(Exception):
    """落子不合法。code 是给机器看的，前端自己翻译成人话。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class Game:
    def __init__(self) -> None:
        # 15 行 × 15 列，0 = 空、1 = 黑、2 = 白
        self.board = [[EMPTY] * SIZE for _ in range(SIZE)]
        self.turn = BLACK
        self.status = "playing"
        self.history: list[tuple[int, int, int]] = []

    def play(self, row: int, col: int) -> None:
        if not (isinstance(row, int) and isinstance(col, int)):
            raise IllegalMove("bad_request", "row/col 必须是整数")
        if not (0 <= row < SIZE and 0 <= col < SIZE):
            raise IllegalMove("out_of_range", f"坐标超出 0..{SIZE - 1}")
        if self.status != "playing":
            raise IllegalMove("game_over", "对局已经结束")
        if self.board[row][col] != EMPTY:
            raise IllegalMove("occupied", "这个位置已经有棋子")

        self.board[row][col] = self.turn
        self.history.append((row, col, self.turn))
        self.turn = WHITE if self.turn == BLACK else BLACK

    def legal_moves(self) -> list[tuple[int, int]]:
        """所有还能下的位置。棋盘是 15×15，最多 225 个。"""
        return [
            (row, col)
            for row in range(SIZE)
            for col in range(SIZE)
            if self.board[row][col] == EMPTY
        ]

    def play_random(self, rng: random.Random | None = None) -> tuple[int, int]:
        """最笨的 AI：在合法位置里闭眼挑一个。

        它存在的意义只是"把回合走下去"，让整个流程先转起来。
        第 3 关会把它换成真正的搜索。
        """
        moves = self.legal_moves()
        if not moves:
            raise IllegalMove("game_over", "棋盘满了")
        row, col = (rng or random).choice(moves)
        self.play(row, col)
        return row, col

    def state(self) -> dict:
        """给前端的完整状态。前端不自己维护棋局，只照着这个画。"""
        return {
            "board": self.board,
            "turn": self.turn,
            "status": self.status,
        }
