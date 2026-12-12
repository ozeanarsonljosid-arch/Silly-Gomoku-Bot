"""任意选手之间的对局：参数包 / v1 / v3 / random。

用于六选手车轮战；参数包使用自己的 simulations / VCF，
v1/v3 使用各自的引擎。
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(REPO / "v3" / "src"))
sys.path.insert(0, str(REPO / "v1" / "src"))

import torch  # noqa: E402

from ozean_v4.env.board import BLACK, is_over, new_game, play, winner  # noqa: E402
from ozean_v4.model_packages import load_registry  # noqa: E402
from ozean_v4.net.evaluator import NetEvaluator  # noqa: E402
from ozean_v4.net.model import load_model  # noqa: E402
from ozean_v4.players import MCTSPlayer, RandomPlayer  # noqa: E402

torch.set_num_threads(1)


class V3Adapter:
    def __init__(self) -> None:
        from gomoku3.registry import build_player

        self.player = build_player("linear-v3-default", rng=random.Random(7))

    def choose(self, position):
        from gomoku3.env.board import Position as V3Position

        return self.player.choose(V3Position(
            board=position.board,
            turn=position.turn,
            last_move=position.last_move,
        ))


class V1Adapter:
    def __init__(self, depth: int = 2) -> None:
        from gomoku_dp.search import Searcher

        self.searcher = Searcher(depth=depth, use_pruning=True, endgame_limit=10)

    def choose(self, position):
        from gomoku_dp.game import Game

        game = Game()
        game.board = [list(row) for row in position.board]
        game.turn = position.turn
        game.status = "playing"
        game.rebuild_hash()
        result = self.searcher.choose(game)
        return (result["row"], result["col"])


def build_player(pid: str, registry, seed: int):
    if pid == "v1":
        return V1Adapter(), False
    if pid == "v3":
        return V3Adapter(), False
    if pid == "random":
        return RandomPlayer(rng=random.Random(seed)), False
    package = registry[pid]
    player = MCTSPlayer(
        NetEvaluator(load_model(package.weights)),
        simulations=package.simulations,
        use_guard=package.use_guard,
        use_vcf=package.use_vcf,
        rng=random.Random(seed),
    )
    return player, True


def main() -> int:
    parser = argparse.ArgumentParser(description="任意选手对局")
    parser.add_argument("--a", required=True)
    parser.add_argument("--b", required=True)
    parser.add_argument("--games", type=int, default=10)
    parser.add_argument("--max-plies", type=int, default=225)
    parser.add_argument("--opening-plies", type=int, default=0)
    parser.add_argument("--opening-radius", type=int, default=2)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    registry = load_registry(ROOT)
    player_a, _ = build_player(args.a, registry, args.seed)
    player_b, _ = build_player(args.b, registry, args.seed + 1)

    def make_opening(seed: int):
        """在中心附近随机走 0~2 步，作为本局固定开局。"""
        from ozean_v4.env.board import EMPTY, SIZE
        rng = random.Random(seed)
        position = new_game()
        moves = []
        centre = SIZE // 2
        for _ in range(args.opening_plies):
            candidates = [
                (row, col)
                for row in range(max(0, centre - args.opening_radius), min(SIZE, centre + args.opening_radius + 1))
                for col in range(max(0, centre - args.opening_radius), min(SIZE, centre + args.opening_radius + 1))
                if position.board[row][col] == EMPTY
            ]
            if not candidates:
                break
            move = rng.choice(candidates)
            position = play(position, move)
            moves.append(move)
        return position, moves

    a_wins = b_wins = draws = 0
    results = []
    started = time.perf_counter()

    for index in range(args.games):
        a_black = index % 2 == 0
        black, white = (player_a, player_b) if a_black else (player_b, player_a)
        position, opening = make_opening(args.seed * 1000 + index)
        played = []
        plies = len(opening)
        while not is_over(position) and plies < args.max_plies:
            move = (black if position.turn == BLACK else white).choose(position)
            played.append(tuple(move))
            position = play(position, move)
            plies += 1
        color = winner(position)
        if color is None:
            draws += 1
            result = "draw"
        elif color == (BLACK if a_black else 2):
            a_wins += 1
            result = args.a
        else:
            b_wins += 1
            result = args.b
        row = {"game": index + 1, "a_black": a_black,
               "opening": [list(move) for move in opening],
               "moves": [list(move) for move in played],
               "all_moves": [list(move) for move in opening + played],
               "plies": plies, "winner": color, "result": result}
        results.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)

    payload = {
        "a": args.a,
        "b": args.b,
        "games": args.games,
        "a_wins": a_wins,
        "b_wins": b_wins,
        "draws": draws,
        "seconds": round(time.perf_counter() - started, 1),
        "results": results,
    }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
