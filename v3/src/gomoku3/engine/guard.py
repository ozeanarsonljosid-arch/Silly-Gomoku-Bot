"""engine/guard.py —— 战术护栏。

唯一职责：能成五直接下；对方能成五必须堵。
不依赖具体模型。
"""

from gomoku3.env.board import makes_five


def forced_move(position, moves):
    """返回必须下的一步（成五 / 堵五）；没有则返回 None。"""
    board = position.board
    player = position.turn
    opponent = 2 if player == 1 else 1

    for move in moves:
        if makes_five(board, move, player):
            return tuple(move)

    for move in moves:
        if makes_five(board, move, opponent):
            return tuple(move)
    return None
