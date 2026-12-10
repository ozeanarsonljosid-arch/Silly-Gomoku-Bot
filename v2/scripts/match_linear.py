"""线性搜索棋手 vs v1 引擎：深度对比实验。

用法：
    # 冒烟（2 局，约 2~3 分钟）
    uv run python scripts/match_linear.py 2 --depth 2

    # 正式实验（20 局，可能 20 分钟以上）
    uv run python scripts/match_linear.py 20 --depth 2

设计：
    · 偶数局：线性搜索执黑，v1 执白
    · 奇数局：v1 执黑，线性搜索执白
    · 每局结束立刻追加一行到 runs/product/linear_vs_v1/<时间戳>/games.jsonl
      → 中断后重跑会自动跳过已完成局数（按行数计）
    · v1 用**默认配置**（time_limit_ms=1000，depth=2，max_depth=4）
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.play import run
from gomoku_v2.bots.linear_search_player import LinearSearchPlayer
from gomoku_v2.bots.search_player import SearchPlayer

DEFAULT_WEIGHTS = Path(__file__).resolve().parents[1] / "runs/rl/linear/2026-12-10-150432/weights.json"
RUNS = Path(__file__).resolve().parents[1] / "runs" / "product" / "linear_vs_v1"


def main() -> int:
    parser = argparse.ArgumentParser(description="线性搜索棋手 vs v1")
    parser.add_argument("games", nargs="?", type=int, default=10)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--top-k", type=int, default=8)
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    parser.add_argument("--time-ms", type=int, default=None,
                        help="每步时间预算（毫秒）；给了就启用迭代加深")
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--tt", action="store_true", help="启用置换表")
    parser.add_argument("--quiescence", action="store_true", help="启用威胁延伸")
    parser.add_argument("--leaf-mode", choices=("best", "static"), default="best")
    parser.add_argument("--search-radius", type=int, default=2)
    parser.add_argument("--out", default=None, help="输出目录（默认 runs/product/linear_vs_v1/<时间戳>）")
    parser.add_argument("--v1-time-ms", type=int, default=1000,
                        help="v1 每步预算；网页版是 5000")
    parser.add_argument("--v1-depth", type=int, default=2)
    parser.add_argument("--v1-max-depth", type=int, default=4,
                        help="v1 最大深度；网页版是 5")
    parser.add_argument("--opening", action="store_true",
                        help="随机开局：前两手的落点从中心 3x3 里随机挑，避免每局重复")
    args = parser.parse_args()

    out_dir = Path(args.out) if args.out else RUNS / time.strftime("%Y-%m-%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl = out_dir / "games.jsonl"

    done = 0
    if jsonl.exists():
        done = sum(1 for _ in jsonl.open(encoding="utf-8"))
        print(f"已有 {done} 局记录，继续跑")

    linear = LinearSearchPlayer(
        args.weights, depth=args.depth, top_k=args.top_k,
        max_depth=args.max_depth, time_limit_ms=args.time_ms,
        use_tt=args.tt, quiescence=args.quiescence,
        leaf_mode=args.leaf_mode, search_radius=args.search_radius,
        name=(f"linear-b{args.time_ms}" if args.time_ms else f"linear-d{args.depth}"))
    # v1 用默认配置（有代表性，但慢）
    engine = SearchPlayer(time_limit_ms=args.v1_time_ms, depth=args.v1_depth,
                          max_depth=args.v1_max_depth)
    print(f"线性(budget={args.time_ms}ms, max_depth={args.max_depth}) vs "
          f"v1({args.v1_time_ms}ms/{args.v1_max_depth}层)；目标 {args.games} 局")

    import random as _random
    _rng = _random.Random(2026)
    center = [(r, c) for r in range(6, 9) for c in range(6, 9)]

    started = time.perf_counter()
    for index in range(done, args.games):
        opening = ()
        if args.opening:
            black_first = _rng.choice(center)
            white_first = _rng.choice([m for m in center if m != black_first])
            opening = (black_first, white_first)

        if index % 2 == 0:
            record = run(linear, engine, opening=opening, move_limit=60.0)
            we_are = "black"
        else:
            record = run(engine, linear, opening=opening, move_limit=60.0)
            we_are = "white"

        our_result = record.result
        won = (our_result == "black_win" and we_are == "black") or \
              (our_result == "white_win" and we_are == "white")
        lost = (record.result in ("black_win", "white_win") and not won)
        row = {
            "index": index + 1,
            "we_are": we_are,
            "result": record.result,
            "won": won,
            "draw": record.result == "draw",
            "plies": record.plies,
            "seconds": record.seconds,
            "timed_out": record.timed_out,
        }
        with jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  第 {index + 1}/{args.games} 局：我们执{we_are}，{record.result}，"
              f"{record.plies} 手，{record.seconds:.1f} 秒"
              f"（累计 {time.perf_counter() - started:.0f} 秒）", flush=True)

    rows = [json.loads(line) for line in jsonl.open(encoding="utf-8")]
    wins = sum(1 for row in rows if row["won"])
    draws = sum(1 for row in rows if row["draw"])
    losses = len(rows) - wins - draws
    print()
    print(f"总战绩：胜 {wins} / 负 {losses} / 和 {draws}　胜率 {wins / len(rows):.1%}")
    print(f"记录：{jsonl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
