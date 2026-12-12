"""参数包车轮战：所有包两两对局，交替黑白。

每个包使用自己的 simulations / use_guard / use_vcf；
所以这是“实际参数包”的对比，不是强制统一配置。

示例：
    cd v4
    uv run python scripts/eval_round_robin.py \
      --packages s800,c100,ref-large,v3-teacher \
      --games-per-pair 2 --out runs/round_robin.json
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.env.board import BLACK, is_over, new_game, play, winner  # noqa: E402
from ozean_v4.model_packages import load_registry  # noqa: E402
from ozean_v4.net.evaluator import NetEvaluator  # noqa: E402
from ozean_v4.net.model import load_model  # noqa: E402
from ozean_v4.players import MCTSPlayer  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="参数包车轮战")
    parser.add_argument(
        "--packages",
        default="s800,c100,ref-large,v3-teacher",
        help="逗号分隔的 package id",
    )
    parser.add_argument("--games-per-pair", type=int, default=2)
    parser.add_argument("--max-plies", type=int, default=225)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--out", default="runs/round_robin.json")
    args = parser.parse_args()

    registry = load_registry(ROOT)
    ids = [part.strip() for part in args.packages.split(",") if part.strip()]
    missing = [pid for pid in ids if pid not in registry]
    if missing:
        raise SystemExit(f"未知模型包: {missing}")

    players = {}
    for pid in ids:
        package = registry[pid]
        evaluator = NetEvaluator(load_model(package.weights))
        players[pid] = (package, evaluator)

    def make_player(pid: str):
        package, evaluator = players[pid]
        return MCTSPlayer(
            evaluator,
            simulations=package.simulations,
            use_guard=package.use_guard,
            use_vcf=package.use_vcf,
            rng=random.Random(args.seed),
        )

    table = {pid: {"wins": 0, "losses": 0, "draws": 0} for pid in ids}
    matches = []
    started = time.perf_counter()

    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            for game_index in range(args.games_per_pair):
                a_black = game_index % 2 == 0
                player_a = make_player(a)
                player_b = make_player(b)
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
                    result = "draw"
                    table[a]["draws"] += 1
                    table[b]["draws"] += 1
                elif color == (BLACK if a_black else 2):
                    result = a
                    table[a]["wins"] += 1
                    table[b]["losses"] += 1
                else:
                    result = b
                    table[b]["wins"] += 1
                    table[a]["losses"] += 1

                row = {
                    "a": a,
                    "b": b,
                    "a_black": a_black,
                    "plies": plies,
                    "winner": color,
                    "result": result,
                }
                matches.append(row)
                print(json.dumps(row, ensure_ascii=False), flush=True)

    elapsed = round(time.perf_counter() - started, 1)
    standings = sorted(
        table.items(),
        key=lambda item: (item[1]["wins"], -item[1]["losses"]),
        reverse=True,
    )
    payload = {
        "packages": ids,
        "games_per_pair": args.games_per_pair,
        "seconds": elapsed,
        "matches": matches,
        "table": table,
        "standings": [{"id": pid, **record} for pid, record in standings],
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
