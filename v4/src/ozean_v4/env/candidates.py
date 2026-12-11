"""env/candidates.py —— 候选点（位棋盘）。

唯一职责：从局面生成可落子的点。
空盘 → 中心 3×3；否则 → 距任一棋子 ≤ radius 的空位。
"""

from ozean_v4.env.board import EMPTY, SIZE


def _index(row: int, col: int) -> int:
    return row * SIZE + col


def _bits(value: int):
    while value:
        low = value & -value
        yield low.bit_length() - 1
        value ^= low


def _neighbour_masks(radius: int) -> tuple:
    masks = []
    for row in range(SIZE):
        for col in range(SIZE):
            bits = 0
            for drow in range(-radius, radius + 1):
                for dcol in range(-radius, radius + 1):
                    r, c = row + drow, col + dcol
                    if 0 <= r < SIZE and 0 <= c < SIZE:
                        bits |= 1 << _index(r, c)
            masks.append(bits)
    return tuple(masks)


NEIGHBOUR_MASKS = {radius: _neighbour_masks(radius) for radius in (1, 2, 3)}

CENTER_OPENING = tuple(
    (row, col)
    for row in range(SIZE // 2 - 1, SIZE // 2 + 2)
    for col in range(SIZE // 2 - 1, SIZE // 2 + 2)
)


def board_masks(board):
    """扫描一次棋盘，返回 (占用掩码, 所有棋子的掩码)。"""
    occupied = 0
    stones = 0
    for row in range(SIZE):
        line = board[row]
        for col in range(SIZE):
            if line[col] != EMPTY:
                bit = 1 << _index(row, col)
                occupied |= bit
                stones |= bit
    return occupied, stones


def candidates(board, radius: int = 3) -> list[tuple]:
    """候选落点列表（自带一次棋盘扫描）。"""
    occupied, stones = board_masks(board)
    return candidates_from_masks(occupied, stones, radius)


def candidates_from_masks(occupied: int, stones: int, radius: int = 3) -> list[tuple]:
    """已经持有位掩码时直接算候选（搜索/对局循环里用）。"""
    if not stones:
        return list(CENTER_OPENING)

    neighbours = NEIGHBOUR_MASKS[radius]
    mask = 0
    for index in _bits(stones):
        mask |= neighbours[index]

    mask &= ~occupied
    return [divmod(index, SIZE) for index in _bits(mask)]
