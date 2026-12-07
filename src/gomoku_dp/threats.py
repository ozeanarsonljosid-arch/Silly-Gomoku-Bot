"""强制胜识别：双四、四三、双活三。

为什么需要它：
    深度 2 的搜索只能看两步，而"双活三"这类杀法要到第三步才兑现，
    搜索看不见，估值也看不出来（两个活三加起来的分，和对方一个冲四差不多）。
    所以这里用**直接数威胁**的办法，把"两步必杀"提前认出来。

三种杀法，统一成两个计数：

    W = 我现在有几个"成五点"        （落一子就五连）
    L = 我现在有几个"能造活四的点"  （落一子就有两个成五点）

    ① W ≥ 2              → 双四 / 活四：对手一次只能堵一个
    ② W ≥ 1 且 L ≥ 1     → 四三：他必须堵四，我的三变活四
    ③ L ≥ 2              → 双活三：他堵一个，另一个变活四

这三种都满足"我下一手，对手堵不完"，也就是**两步之内必胜**。
"""

from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE

DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _other(p: int) -> int:
    return WHITE if p == BLACK else BLACK


def _run(board, row, col, drow, dcol, player):
    n = 0
    r, c = row + drow, col + dcol
    while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
        n += 1
        r += drow
        c += dcol
    return n


def _creates_win(board, row, col, player):
    """在这个空点落 player，能不能立刻成五。"""
    for drow, dcol in DIRECTIONS:
        span = 1 + _run(board, row, col, drow, dcol, player) + _run(board, row, col, -drow, -dcol, player)
        if span >= 5:
            return True
    return False


def _live_four_directions(board, row, col, player):
    """在这个空点落 player，能在哪些方向上造出"活四"。

    返回方向集合。**同一个活三的两个端点方向相同**，
    所以只有"不同方向"才算两个独立威胁。
    """
    dirs = set()
    for drow, dcol in DIRECTIONS:
        left = _run(board, row, col, -drow, -dcol, player)
        right = _run(board, row, col, drow, dcol, player)
        if 1 + left + right != 4:
            continue
        ends = 0
        for sign, steps in ((-1, left + 1), (1, right + 1)):
            r = row + sign * steps * drow
            c = col + sign * steps * dcol
            if 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == EMPTY:
                ends += 1
        if ends == 2:
            dirs.add((drow, dcol))
    return dirs


def _creates_live_four(board, row, col, player):
    return bool(_live_four_directions(board, row, col, player))


def _empty_near_stones(board):
    cells = []
    for r in range(SIZE):
        for c in range(SIZE):
            if board[r][c] != EMPTY:
                continue
            for drow, dcol in DIRECTIONS + ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1)):
                rr, cc = r + drow, c + dcol
                if 0 <= rr < SIZE and 0 <= cc < SIZE and board[rr][cc] != EMPTY:
                    cells.append((r, c))
                    break
    return cells


def count_threats(board, player):
    """返回 (成五点列表, 能造活四的点列表, 这些活四覆盖的方向集合)。"""
    wins, live_four_makers, live_four_dirs = [], [], set()
    for (r, c) in _empty_near_stones(board):
        if _creates_win(board, r, c, player):
            wins.append((r, c))
        dirs = _live_four_directions(board, r, c, player)
        if dirs:
            live_four_makers.append((r, c))
            live_four_dirs |= dirs
    return wins, live_four_makers, live_four_dirs


def find_forced_win(board, player):
    """找一个"两步之内必胜"的点。

    返回 (move, kind)，kind 是 "双四"/"四三"/"双活三"；没有就返回 (None, None)。
    """
    wins_now, makers_now, _ = count_threats(board, player)

    # 已经能一步成五，直接算赢
    if wins_now:
        return wins_now[0], "成五"

    for (r, c) in _empty_near_stones(board):
        board[r][c] = player
        wins, makers, dirs = count_threats(board, player)
        board[r][c] = EMPTY

        if len(wins) >= 2:
            return (r, c), "双四"
        if len(wins) >= 1 and makers:
            return (r, c), "四三"
        if len(makers) >= 2 and len(dirs) >= 2:
            return (r, c), "双活三"
    return None, None
