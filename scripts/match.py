"""两个版本对局，统计胜率。

用法：
    python scripts/match.py                      # 默认：深度 2 vs 1 秒迭代加深
    python scripts/match.py --openings 10        # 用 10 个开局（每个开局下两盘，黑白各一次）
    python scripts/match.py --time-b 600         # B 方改成 600 毫秒预算

设计要点：
    · 开局固定 —— 否则两个确定性的引擎每次都下同一盘棋
    · 黑白各一次 —— 抵消先手优势
    · 结果写进 JSON —— 数据要留档，Pre 上要用
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_dp.game import BLACK, WHITE, Game  # noqa: E402
from gomoku_dp.search import Searcher  # noqa: E402

# 十个开局：前几手固定，之后交给两个引擎
OPENINGS = [
    [(7, 7)],
    [(7, 7), (7, 8)],
    [(7, 7), (6, 6)],
    [(7, 7), (8, 8)],
    [(7, 7), (7, 6)],
    [(6, 7), (6, 8)],
    [(8, 7), (8, 6)],
    [(7, 7), (6, 7), (8, 7)],
    [(7, 7), (8, 8), (6, 6)],
    [(7, 7), (7, 8), (6, 6)],
]

MAX_PLIES = 120   # 超过就算和棋（两个引擎互相堵死的局面）


def make_engine(side: str, depth: int, time_ms: int | None):
    """side: 'A' 用固定深度；'B' 用时间预算。"""
    if side == "B" and time_ms:
        return Searcher(time_limit_ms=time_ms)
    return Searcher(depth=depth)


def play_one(opening, a_is_black: bool, depth_a: int, time_b: int):
    """下一盘。返回 (winner, plies, seconds)。winner 是 'A' / 'B' / 'draw'。"""
    game = Game()
    for row, col in opening:
        if game.status != "playing":
            break
        game.play(row, col)

    engines = {
        "A": make_engine("A", depth_a, None),
        "B": make_engine("B", depth_a, time_b),
    }

    started = time.perf_counter()
    while game.status == "playing" and len(game.history) < MAX_PLIES:
        side = "A" if (game.turn == BLACK) == a_is_black else "B"
        result = engines[side].choose(game)
        if result["row"] is None:
            break
        game.play(result["row"], result["col"])

    elapsed = time.perf_counter() - started
    if game.status == "black_win":
        winner = "A" if a_is_black else "B"
    elif game.status == "white_win":
        winner = "B" if a_is_black else "A"
    else:
        winner = "draw"
    return winner, len(game.history), elapsed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--openings", type=int, default=len(OPENINGS))
    parser.add_argument("--depth-a", type=int, default=2)
    parser.add_argument("--time-b", type=int, default=1000)
    parser.add_argument("--out", default="available_material/experiments/match.json")
    args = parser.parse_args()

    openings = OPENINGS[: args.openings]
    games = []

    print(f"A = 固定深度 {args.depth_a}    B = {args.time_b} ms 迭代加深")
    print(f"开局 {len(openings)} 个 × 黑白各一局 = {len(openings) * 2} 局\n")

    for index, opening in enumerate(openings):
        for a_is_black in (True, False):
            winner, plies, secs = play_one(opening, a_is_black, args.depth_a, args.time_b)
            color = "黑" if a_is_black else "白"
            games.append({
                "opening": index + 1,
                "a_color": color,
                "winner": winner,
                "plies": plies,
                "seconds": round(secs, 1),
            })
            print(f"  开局{index + 1:>2} A执{color}：{winner:>4}  {plies:>3} 手  {secs:>5.1f}s")

    a_wins = sum(1 for g in games if g["winner"] == "A")
    b_wins = sum(1 for g in games if g["winner"] == "B")
    draws = sum(1 for g in games if g["winner"] == "draw")

    summary = {
        "A": f"固定深度 {args.depth_a}",
        "B": f"{args.time_b} ms 迭代加深",
        "games": len(games),
        "a_wins": a_wins,
        "b_wins": b_wins,
        "draws": draws,
        "total_seconds": round(sum(g["seconds"] for g in games), 1),
        "detail": games,
    }

    print(f"\n结果：A 胜 {a_wins}　B 胜 {b_wins}　和 {draws}（共 {len(games)} 局）")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已存到 {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
