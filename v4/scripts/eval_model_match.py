"""两个 v4 权重直接 head-to-head。

用途：
  比较“100 局 C 权重”和“10 局 s800 权重”，
  避免两者都只对 v1/v3，无法判断谁更强。

示例：
    cd v4
    uv run python scripts/eval_model_match.py \
      --a runs/katago_rl/c-100x800/weights.pt \
      --b runs/katago_rl/large-kl02-s800/weights.pt \
      --games 20 --simulations 600 --vcf
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.env.board import BLACK, is_over, new_game, play, winner  # noqa: E402
from ozean_v4.net.evaluator import NetEvaluator  # noqa: E402
from ozean_v4.net.model import load_model  # noqa: E402
from ozean_v4.players import MCTSPlayer  # noqa: E402

torch.set_num_threads(1)


def main() -> int:
    parser = argparse.ArgumentParser(description="两个 v4 权重互打")
    parser.add_argument("--a", required=True, help="A 权重")
    parser.add_argument("--b", required=True, help="B 权重")
    parser.add_argument("--games", type=int, default=20)
    parser.add_argument("--simulations", type=int, default=600)
    parser.add_argument("--max-plies", type=int, default=225)
    parser.add_argument("--vcf", action="store_true", help="双方都启用 VCF")
    parser.add_argument("--a-vcf", action="store_true", help="只给 A 启用 VCF")
    parser.add_argument("--b-vcf", action="store_true", help="只给 B 启用 VCF")
    parser.add_argument("--out", default=None)
    parser.add_argument("--seed", type=int, default=123)
    args = parser.parse_args()

    model_a = load_model(args.a)
    model_b = load_model(args.b)
    player_a = MCTSPlayer(
        NetEvaluator(model_a),
        simulations=args.simulations,
        use_guard=True,
        use_vcf=args.vcf or args.a_vcf,
        rng=random.Random(args.seed),
    )
    player_b = MCTSPlayer(
        NetEvaluator(model_b),
        simulations=args.simulations,
        use_guard=True,
        use_vcf=args.vcf or args.b_vcf,
        rng=random.Random(args.seed + 1),
    )

    score_a = 0
    wins_a = wins_b = draws = 0
    results = []
    started = time.perf_counter()

    for index in range(args.games):
        a_black = index % 2 == 0
        black, white = (player_a, player_b) if a_black else (player_b, player_a)
        position = new_game()
        plies = 0

        while not is_over(position) and plies < args.max_plies:
            position = play(
                position,
                (black if position.turn == BLACK else white).choose(position),
            )
            plies += 1

        color = winner(position)
        if color is None:
            draws += 1
            a_won = False
        elif color == (BLACK if a_black else 2):
            wins_a += 1
            a_won = True
        else:
            wins_b += 1
            a_won = False
        score_a += int(a_won)

        row = {
            "game": index + 1,
            "a_black": a_black,
            "plies": plies,
            "winner": color,
            "a_won": a_won,
        }
        results.append(row)
        print(row, flush=True)

    payload = {
        "a": args.a,
        "b": args.b,
        "games": args.games,
        "simulations": args.simulations,
        "vcf": args.vcf,
        "a_vcf": args.vcf or args.a_vcf,
        "b_vcf": args.vcf or args.b_vcf,
        "a_wins": wins_a,
        "b_wins": wins_b,
        "draws": draws,
        "a_score": score_a,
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
