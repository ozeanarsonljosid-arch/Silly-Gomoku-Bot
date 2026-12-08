"""对局编排：让两个玩家下完一局。

arena 只做三件事：读 turn、问人、交给 core。
它不判断输赢——那归 core；它只负责计时和记账。
"""

import time

from gomoku_v2.arena.record import Record
from gomoku_v2.core.position import BLACK
from gomoku_v2.core.result import is_over, winner
from gomoku_v2.core.rules import new_game, play

MOVE_LIMIT = 30.0          # 每一步的默认上限（秒）


def step(position, black, white):
    """轮到谁就问谁，落一子，返回新局面。

    单独抽出来，是为了让"跑完一整局"和"人机一步一步下"共用同一段逻辑。
    """
    player = black if position.turn == BLACK else white
    move = player.choose(position)
    return play(position, move)


def run(black, white, opening=(), max_plies: int = 225,
        move_limit: float = MOVE_LIMIT) -> Record:
    """下一整局，返回 Record。

    超时是**事后判定**：每一步算完之后量一下用了多久，
    超过 move_limit 就把这一方记为超时、判负并结束本局。
    """
    started = time.perf_counter()
    position = new_game()
    moves, move_seconds = [], []

    for move in opening:
        position = play(position, tuple(move))
        moves.append(tuple(move))
        move_seconds.append(0.0)

    timed_out = None
    while not is_over(position) and len(moves) < max_plies:
        mover = "black" if position.turn == BLACK else "white"
        begin = time.perf_counter()
        position = step(position, black, white)
        elapsed = round(time.perf_counter() - begin, 4)

        moves.append(position.last_move)
        move_seconds.append(elapsed)
        if elapsed > move_limit:
            timed_out = mover
            break

    return _make_record(black, white, moves, move_seconds, position,
                        started, max_plies, move_limit, timed_out)

def _make_record(black, white, moves, move_seconds, position,
                 started, max_plies, move_limit, timed_out) -> Record:
    """把结果整理成 Record（独立出来，让 run 保持短）。"""
    if timed_out is not None:
        result = "white_win" if timed_out == "black" else "black_win"
    else:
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
        move_limit=move_limit,
        move_seconds=move_seconds,
        timed_out=timed_out,
    )
