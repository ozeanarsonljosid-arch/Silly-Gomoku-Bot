"""候选点生成（位棋盘版）。

为什么单独一个模块：
    对局、训练、评估都需要"哪些点值得算"，三者必须用同一套规则；
    而 S22.3 的搜索会反复调用它，必须便宜。

做法：
    把 15×15 棋盘压成 225 位整数。
    预先算好"每个格子半径 r 内的邻居掩码"，一格一个整数。
    候选 = 所有棋子邻居掩码的按位或，再去掉已占用的格子。

规则（decisions D23）：
    空盘 → 中心 3×3；
    否则 → 距任一棋子 ≤ radius 的空位。
"""

from gomoku_v2.core.position import EMPTY, SIZE

CELLS = SIZE * SIZE
FULL_MASK = (1 << CELLS) - 1


def _index(row: int, col: int) -> int:
    return row * SIZE + col


def _cell_indexes():
    return [divmod(index, SIZE) for index in range(CELLS)]


def _neighbour_masks(radius: int) -> tuple:
    """每个格子半径 radius 内（含自己）的位掩码，共 225 个。"""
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

# 空盘时的中心 3×3（五子棋惯例，避免第一手下到角落）
CENTER_OPENING = tuple(
    (row, col)
    for row in range(SIZE // 2 - 1, SIZE // 2 + 2)
    for col in range(SIZE // 2 - 1, SIZE // 2 + 2)
)


def candidates(board, radius: int = 3) -> list[tuple]:
    """候选落点列表（自带一次棋盘扫描）。

    空盘 → 中心 3×3；否则 → 距任一棋子 ≤ radius 的空位。
    """
    occupied, stones = board_masks(board)
    return candidates_from_masks(occupied, stones, radius)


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


def candidates_from_masks(occupied: int, stones: int, radius: int = 3) -> list[tuple]:
    """已经持有位掩码时直接算候选（搜索/对局循环里用，省一次扫描）。"""
    if not stones:
        return list(CENTER_OPENING)

    mask = 0
    rest = stones
    neighbours = NEIGHBOUR_MASKS[radius]
    while rest:
        low = rest & -rest
        mask |= neighbours[low.bit_length() - 1]
        rest ^= low

    mask &= ~occupied
    result = []
    while mask:
        low = mask & -mask
        result.append(divmod(low.bit_length() - 1, SIZE))
        mask ^= low
    return result
