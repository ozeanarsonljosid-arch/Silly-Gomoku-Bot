"""两个深度互打：验证"深度本身"是否带来提升（不涉 v1，快）。

用法：
    uv run python scripts/compare_depths.py 20

偶数局：deep 执黑；奇数局：deep 执白。
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.play import run
from gomoku_v2.bots.linear_search_player import LinearSearchPlayer

DEFAULT_WEIGHTS = Path(__file__).resolve().parents[1] / "runs/rl/linear/2026-12-10-150432/weights.json"
RUNS = Path(__file__).resolve().parents[1] / "runs" / "product" / "depth_compare"


def main() -> int:
    parser = argparse.ArgumentParser(description="深度对比（互打）")
    parser.add_argument("games", nargs="?", type=int, default=20)
    parser.add_argument("--deep", type=int, default=2)
    parser.add_argument("--shallow", type=int, default=1)
    parser.add_argument("--top-k", type=int, default=8)
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    out_dir = Path(args.out) if args.out else RUNS / time.strftime("%Y-%m-%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl = out_dir / "games.jsonl"

    deep = LinearSearchPlayer(args.weights, depth=args.deep, top_k=args.top_k,
                              name=f"linear-d{args.deep}")
    shallow = LinearSearchPlayer(args.weights, depth=args.shallow, top_k=args.top_k,
                                 name=f"linear-d{args.shallow}")

    started = time.perf_counter()
    for index in range(args.games):
        if index % 2 == 0:
            record = run(deep, shallow, move_limit=60.0)
            we_are = "black"
        else:
            record = run(shallow, deep, move_limit=60.0)
            we_are = "white"

        won = (record.result == "black_win" and we_are == "black") or \
              (record.result == "white_win" and we_are == "white")
        row = {
            "index": index + 1, "we_are": we_are, "result": record.result,
            "won": won, "draw": record.result == "draw",
            "plies": record.plies, "seconds": record.seconds,
        }
        with jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  第 {index + 1}/{args.games} 局：深 {args.deep} 执{we_are} → {record.result}，"
              f"{record.plies} 手，{record.seconds:.1f} 秒（累计 {time.perf_counter() - started:.0f} 秒）",
              flush=True)

    rows = [json.loads(line) for line in jsonl.open(encoding="utf-8")]
    print(f"\n深度 {args.deep} 对 深度 {args.shallow}："
          f"胜 {sum(r['won'] for r in rows)} / {len(rows)}，"
          f"和 {sum(r['draw'] for r in rows)}")
    print(f"记录：{jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
