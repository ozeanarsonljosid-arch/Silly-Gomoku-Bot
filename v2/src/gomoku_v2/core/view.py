"""把局面翻译成前端能直接用的字典。

前端只认 JSON：棋盘、轮到谁、上一手、是否结束、谁赢了。
"""

from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.core.result import is_over, winner


def describe(position) -> dict:
    """返回一个可直接 json.dumps 的字典。"""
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
