"""残局精确求解：空位不多时，把结果算成真值（必胜 / 和棋 / 必败）。

和 `search.py` 的分工：
    搜索用**估分**，快但不保证对；这里用**穷举 + 记忆化**，慢但一定对。
    所以只在"空位 ≤ max_empty"时启用。

核心是三条判据（从"轮到走棋的一方"看）：
    ① 随便一子就成五             → 必胜
    ② 有一手，走完对手是"必败"    → 必胜
    ③ 所有走法都让对手"必胜"      → 必败
    ④ 其余                       → 和棋

状态编码有一个坑（踩过）：
    **key 必须是整个局面，不能只用"哪些格子空着"。**
    同样两个空位，先填 A 后填 B 与反过来，颜色不同、局面完全不同。
    这里把空位上的取值（0/1/2）拼成 key 就足够了 —— 棋盘其余部分在求解过程中不变。
"""

from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE

# 结果，从"轮到走棋的一方"视角
WIN = 1
DRAW = 0
LOSS = -1

MAX_EMPTY = 12  # 空位超过这个数就不算；12 个空位最多 2**12 = 4096 个局面

_DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _run(board: list[list[int]], row: int, col: int, drow: int, dcol: int, player: int) -> int:
    """从 (row,col) 出发沿一个方向，数连续的同色子（不含起点）。"""
    count = 0
    r, c = row + drow, col + dcol
    while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
        count += 1
        r += drow
        c += dcol
    return count


def _makes_five(board: list[list[int]], row: int, col: int, player: int) -> bool:
    """假设 player 落在 (row,col)，是否立刻成五。"""
    for drow, dcol in _DIRECTIONS:
        span = (
            1
            + _run(board, row, col, drow, dcol, player)
            + _run(board, row, col, -drow, -dcol, player)
        )
        if span >= 5:
            return True
    return False


def empty_cells(board: list[list[int]]) -> list[tuple[int, int]]:
    return [(r, c) for r in range(SIZE) for c in range(SIZE) if board[r][c] == EMPTY]


class EndgameSolver:
    """带缓存的求解器。

    搜索会在很多叶子上问"这个残局值多少"，同一局面反复出现，
    所以缓存要跨调用保留（这就是记忆化的收益）。
    """

    def __init__(self, max_empty: int = MAX_EMPTY):
        self.max_empty = max_empty
        self.cache: dict[tuple, int] = {}
        self.hits = 0

    def solve(
        self,
        board: list[list[int]],
        player: int,
        cells: list[tuple[int, int]] | None = None,
    ) -> dict:
        """返回 {"result", "move", "states", "hits"}。

        result 是 player 的最优结果；move 是达成该结果的第一手。
        `cells` 不传时 = 全盘空位；传了就用给定的这几格（测试和小棋盘用）。
        空位太多时 result / move 都是 None。
        """
        cells = empty_cells(board) if cells is None else list(cells)
        if len(cells) > self.max_empty:
            return {"result": None, "move": None, "states": 0, "hits": 0}

        memo = self.cache
        hits_before = self.hits
        states = 0
        opponent_of = lambda p: WHITE if p == BLACK else BLACK

        def outcome(turn: int) -> int:
            """轮到 turn 走时，turn 的最优结果。"""
            nonlocal states

            # ★ key 含颜色：把空位上的取值拼起来（其余格子不变）
            key = (tuple(board[r][c] for r, c in cells), turn)
            cached = memo.get(key)
            if cached is not None:
                self.hits += 1
                return cached
            states += 1

            if all(board[r][c] != EMPTY for r, c in cells):
                memo[key] = DRAW           # 棋盘满了，谁也成不了五
                return DRAW

            any_draw = False
            for row, col in cells:
                if board[row][col] != EMPTY:
                    continue

                board[row][col] = turn
                if _makes_five(board, row, col, turn):
                    board[row][col] = EMPTY
                    memo[key] = WIN         # ① 一子成五
                    return WIN

                reply = outcome(opponent_of(turn))   # ② 对手的最优结果
                board[row][col] = EMPTY

                if reply == LOSS:           # 对手必败 → 我必胜
                    memo[key] = WIN
                    return WIN
                if reply == DRAW:
                    any_draw = True

            memo[key] = DRAW if any_draw else LOSS   # ④ 和棋 / ③ 必败
            return memo[key]

        # 先看有没有"一步成五"：有就直接下，别绕远路
        for row, col in cells:
            if board[row][col] != EMPTY:
                continue
            board[row][col] = player
            wins_at_once = _makes_five(board, row, col, player)
            board[row][col] = EMPTY
            if wins_at_once:
                return {"result": WIN, "move": (row, col), "states": 1, "hits": 0}

        result = outcome(player)

        # 到根节点找出"该走哪一手"：第一个能导致 result 的空位
        best_move = None
        for row, col in cells:
            if board[row][col] != EMPTY:
                continue
            board[row][col] = player
            if _makes_five(board, row, col, player):
                value = WIN
            else:
                value = -outcome(opponent_of(player))
            board[row][col] = EMPTY
            if value == result:
                best_move = (row, col)
                break

        return {
            "result": result,
            "move": best_move,
            "states": states,
            "hits": self.hits - hits_before,
        }


def solve(
    board: list[list[int]],
    player: int,
    max_empty: int = MAX_EMPTY,
    cells: list[tuple[int, int]] | None = None,
) -> dict:
    """一次性求解（不带缓存）。搜索里应该用 EndgameSolver 复用缓存。"""
    return EndgameSolver(max_empty).solve(board, player, cells)
