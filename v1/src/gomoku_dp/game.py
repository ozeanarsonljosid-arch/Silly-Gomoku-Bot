"""一局棋的状态与规则（第一阶段只做最必要的部分）。

刻意很小：只管"能不能落子"和"轮到谁"。
胜负判定、五连检测留给第 2 关——那时会有专门的测试盯它。
"""

import random

SIZE = 15
WIN_LEN = 5  # 连成几个算赢；将来想试"四子棋"只改这里

EMPTY = 0
BLACK = 1
WHITE = 2

# 四个方向：横、竖、斜右下、斜左下。
# 反方向不用写——起点扫过整盘时，反方向会从另一头被数到。
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


# Zobrist 哈希表：给"每个格子上放某种颜色"分配一个随机 64 位数。
# 落子/撤销时只做异或，于是"同一个局面"必然得到同一个数（与走法顺序无关）。
# 固定种子是为了可复现：同样的棋局，两次运行得到同一个哈希。
_ZOBRIST_SEED = 20261207


def _make_zobrist() -> list[list[list[int]]]:
    import random as _random

    rng = _random.Random(_ZOBRIST_SEED)
    return [[[rng.getrandbits(64) for _ in range(SIZE)] for _ in range(SIZE)] for _ in range(3)]


_ZOBRIST = _make_zobrist()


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
        self.history: list[tuple[int, int, int, str]] = []
        self.hash = 0          # 当前局面的 Zobrist 哈希（落子/撤销时增量更新）

    def play(self, row: int, col: int) -> None:
        if not (isinstance(row, int) and isinstance(col, int)):
            raise IllegalMove("bad_request", "row/col 必须是整数")
        if not (0 <= row < SIZE and 0 <= col < SIZE):
            raise IllegalMove("out_of_range", f"坐标超出 0..{SIZE - 1}")
        if self.status != "playing":
            raise IllegalMove("game_over", "对局已经结束")
        if self.board[row][col] != EMPTY:
            raise IllegalMove("occupied", "这个位置已经有棋子")

        previous_status = self.status
        self.board[row][col] = self.turn
        self.hash ^= _ZOBRIST[self.turn][row][col]
        self.history.append((row, col, self.turn, previous_status))

        # 刚落下的这一方有没有连成五子？（只看落点周围，O(1)）
        if self._has_five_at(row, col, self.turn):
            self.status = "black_win" if self.turn == BLACK else "white_win"
            return

        # 没赢，但棋盘满了——和棋
        if not self.legal_moves():
            self.status = "draw"
            return

        self.turn = WHITE if self.turn == BLACK else BLACK

    def rebuild_hash(self) -> int:
        """按当前棋盘重算一次哈希。

        正常对局用不到（play/undo 会增量维护）；
        但测试里经常直接改 board，这时哈希会是旧的，调用一下即可对齐。
        """
        h = 0
        for row in range(SIZE):
            for col in range(SIZE):
                value = self.board[row][col]
                if value != EMPTY:
                    h ^= _ZOBRIST[value][row][col]
        self.hash = h
        return h

    def undo(self) -> None:
        """撤销最后一手。

        搜索要反复"下一手、算分、撤回"，所以撤销必须能精确还原：
        棋盘、轮到谁、对局状态，三样都要回去。
        """
        if not self.history:
            raise IllegalMove("nothing_to_undo", "没有可撤销的落子")

        row, col, player, previous_status = self.history.pop()
        self.hash ^= _ZOBRIST[player][row][col]
        self.board[row][col] = EMPTY
        self.turn = player
        self.status = previous_status
    def _line_length(self, row: int, col: int, drow: int, dcol: int, player: int) -> int:
        """从 (row,col) 出发，沿 (drow,dcol) 连续同色棋子的个数（含起点）。"""
        length = 0
        r, c = row, col
        while 0 <= r < SIZE and 0 <= c < SIZE and self.board[r][c] == player:
            length += 1
            r += drow
            c += dcol
        return length

    def _has_five(self, player: int) -> bool:
        """朴素版：整盘扫描，任一方向出现 ≥5 连就算赢。

        慢，但绝对正确。下一版会改成"只从刚落的那颗子出发"，
        那时用这一版当标准答案，两版对拍。
        """
        for row in range(SIZE):
            for col in range(SIZE):
                if self.board[row][col] != player:
                    continue
                for drow, dcol in DIRECTIONS:
                    if self._line_length(row, col, drow, dcol, player) >= WIN_LEN:
                        return True
        return False

    def _count_side(self, row: int, col: int, drow: int, dcol: int, player: int) -> int:
        """从 (row,col) 的**下一格**开始，沿方向数同色子（不含起点）。"""
        count = 0
        r, c = row + drow, col + dcol
        while 0 <= r < SIZE and 0 <= c < SIZE and self.board[r][c] == player:
            count += 1
            r += drow
            c += dcol
        return count

    def _has_five_at(self, row: int, col: int, player: int) -> bool:
        """聪明版：只检查经过落点的四条线（O(1)，最多约 32 次比较）。

        依据：这一步之前棋盘上没有五连，所以新出现的五连一定经过刚落下的子。
        """
        if self.board[row][col] != player:
            return False

        for drow, dcol in DIRECTIONS:
            total = 1  # 落点自己
            total += self._count_side(row, col, drow, dcol, player)
            total += self._count_side(row, col, -drow, -dcol, player)
            if total >= WIN_LEN:
                return True
        return False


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
