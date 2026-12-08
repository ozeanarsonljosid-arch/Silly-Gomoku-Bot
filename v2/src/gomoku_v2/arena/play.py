"""对局编排：让两个玩家下完一局。

arena 只做三件事：读 turn、问人、交给 core。
它不判断输赢——那归 core。
"""

import time

from gomoku_v2.arena.record import Record
from gomoku_v2.core.position import BLACK
from gomoku_v2.core.result import is_over, winner
from gomoku_v2.core.rules import new_game, play


def step(position, black, white):
    """轮到谁就问谁，落一子，返回新局面。

    单独抽出来，是为了让"跑完一整局"和"人机一步一步下"共用同一段逻辑。
    """
    player = black if position.turn == BLACK else white
    move = player.choose(position)
    return play(position, move)


def run(black, white, opening=(), max_plies: int = 225) -> Record:
    """下一整局，返回 Record。"""
    started = time.perf_counter()
    position = new_game()
    moves = []

    for move in opening:
        position = play(position, tuple(move))
        moves.append(tuple(move))

    while not is_over(position) and len(moves) < max_plies:
        position = step(position, black, white)
        moves.append(position.last_move)

    return _make_record(black, white, moves, position, started, max_plies)


def _make_record(black, white, moves, position, started, max_plies) -> Record:
    """把结果整理成 Record（独立出来，让 run 保持短）。"""
    champion = winner(position)
    if champion == BLACK:
        result = "black_win"
    elif champion is not None:
        result = "white_win"
    elif len(moves) >= max_plies:
        result = "max_plies"
    else:
        result = "draw"

    return Record(
        black=black.name,
        white=white.name,
        moves=moves,
        result=result,
        plies=len(moves),
        seconds=round(time.perf_counter() - started, 4),
    )
