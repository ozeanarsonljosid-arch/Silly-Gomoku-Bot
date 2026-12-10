"""S3 的新增：判赢与终局。

只查"最后一手"——因为之前的局面每次落子后都查过（见 docs/Plan/M0-步骤.md）。
"""

from gomoku_v2.core.position import EMPTY, SIZE
from gomoku_v2.core.rules import new_game, play

DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _makes_five(board, row: int, col: int, player: int) -> bool:
    """以 (row, col) 为中心，四个方向数连子，有没有达到 5。"""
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


def makes_five(board, move, player) -> bool:
    """把 (row, col) 填成 player 后，是否立刻成五。

    给"战术护栏"用：落子前判断这一步会不会直接赢。
    """
    row, col = move
    return _makes_five(board, row, col, player)


def winner(position) -> int | None:
    """谁赢了：1 / 2 / None（没人赢）。"""
    if position.last_move is None:
        return None
    row, col = position.last_move
    player = position.board[row][col]
    return player if _makes_five(position.board, row, col, player) else None


def board_full(position) -> bool:
    """棋盘满了没有。"""
    return all(cell != EMPTY for row in position.board for cell in row)


def is_over(position) -> bool:
    """这一局结束了吗（有人赢，或棋盘满）。"""
    return winner(position) is not None or board_full(position)
