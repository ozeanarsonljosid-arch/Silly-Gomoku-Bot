"""规则：开局与落子。

设计依据：docs/decisions.md 的 D6 —— play 是纯函数，
输入旧局面，返回新局面；旧对象一个字节都不改。
"""

from gomoku_v2.core.position import BLACK, EMPTY, SIZE, WHITE, Position


def empty_board() -> tuple:
    """15×15 全空棋盘（元组套元组）。"""
    return tuple(tuple(EMPTY for _ in range(SIZE)) for _ in range(SIZE))


def new_game() -> Position:
    """摆一盘空棋：黑先，没有上一手。"""
    return Position(board=empty_board(), turn=BLACK, last_move=None)


def play(position: Position, move: tuple) -> Position:
    """在 position 上落一子，返回**新**局面。

    出错（越界 / 该格已有子）时抛 ValueError。
    """
    row, col = move

    if not (0 <= row < SIZE and 0 <= col < SIZE):
        raise ValueError(f"落点越界: ({row}, {col})")
    if position.board[row][col] != EMPTY:
        raise ValueError(f"这格已经有子了: ({row}, {col})")

    # 复制一份再改 —— 旧局面不动
    board = [list(r) for r in position.board]
    board[row][col] = position.turn

    return Position(
        board=tuple(tuple(r) for r in board),
        turn=WHITE if position.turn == BLACK else BLACK,
        last_move=(row, col),
    )


def legal_moves(position: Position) -> list[tuple]:
    """所有还能落子的点。"""
    return [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if position.board[row][col] == EMPTY
    ]
