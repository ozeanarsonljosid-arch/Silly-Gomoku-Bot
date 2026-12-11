"""棋盘、规则、判胜、JSON 视图。

Ozean-v4 的纯规则层：不依赖 torch，也不依赖搜索。
唯一职责：局面快照、落子、判断结束。
"""

from dataclasses import dataclass

BLACK, WHITE, EMPTY = 1, 2, 0
SIZE = 15

DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


@dataclass(frozen=True)
class Position:
    """一局棋在某一刻的完整快照：棋盘、轮到谁、上一手。"""

    board: tuple
    turn: int = BLACK
    last_move: tuple | None = None


def empty_board() -> tuple:
    """15×15 全空棋盘（元组套元组，便于哈希和复用）。"""
    return tuple(tuple(EMPTY for _ in range(SIZE)) for _ in range(SIZE))


def new_game() -> Position:
    """空盘开局：黑先，没有上一手。"""
    return Position(board=empty_board(), turn=BLACK, last_move=None)


def play(position: Position, move: tuple) -> Position:
    """落一子，返回新局面；旧局面保持不变。"""
    row, col = move
    if not (0 <= row < SIZE and 0 <= col < SIZE):
        raise ValueError(f"落点越界: ({row}, {col})")
    if position.board[row][col] != EMPTY:
        raise ValueError(f"这格已经有子了: ({row}, {col})")

    board = [list(line) for line in position.board]
    board[row][col] = position.turn
    return Position(
        board=tuple(tuple(line) for line in board),
        turn=WHITE if position.turn == BLACK else BLACK,
        last_move=(row, col),
    )


def legal_moves(position: Position) -> list[tuple]:
    """所有还能落子的点（MCTS 用它做 policy mask）。"""
    return [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if position.board[row][col] == EMPTY
    ]


def _makes_five(board, row: int, col: int, player: int) -> bool:
    """以 (row, col) 为中心，四个方向数连子，是否达到 5。"""
    for drow, dcol in DIRECTIONS:
        count = 1
        for sign in (1, -1):
            r, c = row + sign * drow, col + sign * dcol
            while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
                count += 1
                r += sign * drow
                c += sign * dcol
        if count >= 5:
            return True
    return False


def makes_five(board, move: tuple, player: int) -> bool:
    """假设 player 落在 move，是否立刻成五（护栏/测试用）。"""
    row, col = move
    return _makes_five(board, row, col, player)


def winner(position: Position) -> int | None:
    """谁赢了：BLACK / WHITE / None。"""
    if position.last_move is None:
        return None
    row, col = position.last_move
    player = position.board[row][col]
    return player if _makes_five(position.board, row, col, player) else None


def board_full(position: Position) -> bool:
    """棋盘是否已满。"""
    return all(cell != EMPTY for row in position.board for cell in row)


def is_over(position: Position) -> bool:
    """一局是否结束：有人五连，或棋盘已满。"""
    return winner(position) is not None or board_full(position)


def describe(position: Position) -> dict:
    """给前端/日志的 JSON 字典。"""
    champion = winner(position)
    if champion == BLACK:
        status = "black_win"
    elif champion == WHITE:
        status = "white_win"
    elif is_over(position):
        status = "draw"
    else:
        status = "playing"

    return {
        "board": [list(row) for row in position.board],
        "turn": position.turn,
        "last_move": list(position.last_move) if position.last_move else None,
        "status": status,
        "winner": champion,
    }
