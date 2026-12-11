"""play.py —— 一局 / 多局编排。

唯一职责：让两个 Player 下完一局，并记录结果。
游戏循环只依赖 players.base.Player。
"""

import json
import time
from dataclasses import dataclass
from pathlib import Path

from gomoku3.env.board import BLACK, board_full, is_over, new_game, play, winner


@dataclass
class Record:
    black: str
    white: str
    moves: list
    result: str
    plies: int
    seconds: float
    timed_out: str | None = None


def play_one(black, white, opening=(), max_plies: int = 225,
             move_limit: float = 60.0) -> Record:
    """下一整局；超时按"事后判定"记负。"""
    started = time.perf_counter()
    position = new_game()
    moves = []

    for move in opening:
        position = play(position, tuple(move))
        moves.append(tuple(move))

    timed_out = None
    while not is_over(position) and len(moves) < max_plies:
        player = black if position.turn == BLACK else white
        begin = time.perf_counter()
        move = player.choose(position)
        elapsed = time.perf_counter() - begin
        position = play(position, tuple(move))
        moves.append(tuple(move))
        if elapsed > move_limit:
            timed_out = "black" if position.turn != BLACK else "white"
            break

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
        elif board_full(position):
            result = "draw"
        else:
            result = "draw"

    return Record(
        black=getattr(black, "name", "black"),
        white=getattr(white, "name", "white"),
        moves=moves,
        result=result,
        plies=len(moves),
        seconds=round(time.perf_counter() - started, 4),
        timed_out=timed_out,
    )


def play_match(a, b, games: int = 10, *, opening_random: bool = True,
               rng=None, move_limit: float = 60.0) -> dict:
    """a 与 b 轮流执黑，返回 {games, wins, losses, draws, seconds}。"""
    import random as _random

    rng = rng if rng is not None else _random.Random()
    center = [(r, c) for r in range(6, 9) for c in range(6, 9)]
    wins = losses = draws = 0
    started = time.perf_counter()

    for index in range(games):
        opening = ()
        if opening_random:
            first = rng.choice(center)
            second = rng.choice([m for m in center if m != first])
            opening = (first, second)

        if index % 2 == 0:
            record = play_one(a, b, opening=opening, move_limit=move_limit)
            ours = record.result == "black_win"
            theirs = record.result == "white_win"
        else:
            record = play_one(b, a, opening=opening, move_limit=move_limit)
            ours = record.result == "white_win"
            theirs = record.result == "black_win"

        if record.result == "draw":
            draws += 1
        elif ours:
            wins += 1
        elif theirs:
            losses += 1

    return {"games": games, "wins": wins, "losses": losses, "draws": draws,
            "seconds": round(time.perf_counter() - started, 3)}


def save_records(records, run_dir) -> Path:
    """把若干局写成 JSONL（每行一局）。"""
    path = Path(run_dir)
    path.mkdir(parents=True, exist_ok=True)
    target = path / "games.jsonl"
    with target.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record.__dict__, ensure_ascii=False) + "\n")
    return target
