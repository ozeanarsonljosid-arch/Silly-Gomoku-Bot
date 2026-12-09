"""3×3 小棋盘：给表格强化学习用的实验沙盘。

为什么单独一份：3×3 只在实验里用，不想为了它给主棋盘加尺寸参数。
棋盘表示：9 个整数的一维元组，0 空 / 1 黑 / 2 白，按行排列。
"""

SIZE = 3
EMPTY, BLACK, WHITE = 0, 1, 2

# 8 条获胜线（行、列、两条斜线），用格子下标表示
LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),      # 三行
    (0, 3, 6), (1, 4, 7), (2, 5, 8),      # 三列
    (0, 4, 8), (2, 4, 6),                 # 两条斜线
)


def new_board() -> tuple:
    """9 个空格。"""
    return (EMPTY,) * 9


def legal_moves(board: tuple) -> list[int]:
    """还能落子的格子下标。"""
    return [index for index, cell in enumerate(board) if cell == EMPTY]


def play(board: tuple, index: int, player: int) -> tuple:
    """在 index 落子，返回**新**棋盘；非法落子抛 ValueError。"""
    if not 0 <= index < 9:
        raise ValueError(f"落点越界: {index}")
    if board[index] != EMPTY:
        raise ValueError(f"这格已经有子了: {index}")

    cells = list(board)
    cells[index] = player
    return tuple(cells)


def winner(board: tuple) -> int | None:
    """谁赢：1 / 2 / None。"""
    for a, b, c in LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    return None


def is_full(board: tuple) -> bool:
    return EMPTY not in board


def is_over(board: tuple) -> bool:
    return winner(board) is not None or is_full(board)


def key(board: tuple) -> str:
    """棋盘 → 9 个字符的字符串（Q 表的键的前半段）。"""
    return "".join(str(cell) for cell in board)
