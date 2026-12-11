"""v4 对 v1 / v3 的 head-to-head 小工具。

示例：
    cd v4
    uv run python scripts/eval_head_to_head.py \
      --weights runs/katago/ref-20x4000/weights.pt \
      --opponent v3 --games 6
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

from ozean_v4.env.board import BLACK, is_over, new_game, play, winner  # noqa: E402
from ozean_v4.net.evaluator import NetEvaluator  # noqa: E402
from ozean_v4.net.model import load_model  # noqa: E402
from ozean_v4.players import MCTSPlayer  # noqa: E402


class V3Adapter:
    def __init__(self) -> None:
        from gomoku3.registry import build_player

        self.player = build_player("linear-v3-default", rng=random.Random(7))

    def choose(self, position):
        from gomoku3.env.board import Position as V3Position

        return self.player.choose(
            V3Position(
                board=position.board,
                turn=position.turn,
                last_move=position.last_move,
            )
        )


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


def main() -> int:
    parser = argparse.ArgumentParser(description="v4 对 v1/v3")
    parser.add_argument("--weights", required=True)
    parser.add_argument("--opponent", choices=("v1", "v3"), default="v3")
    parser.add_argument("--games", type=int, default=6)
    parser.add_argument("--simulations", type=int, default=100)
    parser.add_argument("--v1-depth", type=int, default=2)
    parser.add_argument("--vcf", action="store_true", help="启用 VCF 连续冲四")
    parser.add_argument("--max-plies", type=int, default=225)
    args = parser.parse_args()

    model = load_model(args.weights)
    v4 = MCTSPlayer(
        NetEvaluator(model),
        simulations=args.simulations,
        use_guard=True,
        use_vcf=args.vcf,
        rng=random.Random(123),
    )
    opponent = V1Adapter(args.v1_depth) if args.opponent == "v1" else V3Adapter()

    score = 0
    results = []
    started = time.perf_counter()
    for index in range(args.games):
        v4_black = index % 2 == 0
        black, white = (v4, opponent) if v4_black else (opponent, v4)
        position = new_game()
        plies = 0
        while not is_over(position) and plies < args.max_plies:
            position = play(
                position,
                (black if position.turn == BLACK else white).choose(position),
            )
            plies += 1
        winner_color = winner(position)
        v4_won = winner_color == (BLACK if v4_black else 2)
        score += int(v4_won)
        row = {
            "game": index + 1,
            "v4_black": v4_black,
            "plies": plies,
            "winner": winner_color,
            "v4_won": v4_won,
        }
        results.append(row)
        print(row, flush=True)

    print(
        json.dumps(
            {
                "weights": args.weights,
                "opponent": args.opponent,
                "score": score,
                "games": args.games,
                "seconds": round(time.perf_counter() - started, 1),
                "results": results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
