"""打印某一批棋谱的统计表。

用法：
    uv run python scripts/stats.py            # 最近一次运行
    uv run python scripts/stats.py 2026-12-08-192207
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.stats import summarize, win_rate
from gomoku_v2.arena.store import load

RUNS = Path(__file__).resolve().parents[1] / "runs"


def pick_run(name: str | None) -> Path | None:
    if name:
        return RUNS / name
    folders = sorted((p for p in RUNS.glob("*") if p.is_dir() and not p.name.startswith("_")),
                     reverse=True)
    return folders[0] if folders else None


def print_table(run_dir: Path, stats: dict) -> None:
    games = stats["games"] or 1
    print(f"运行 {run_dir.name}（{stats['games']} 局）")
    print(f"  黑胜     {stats['black_win']:>4}  ({win_rate(stats, 'black'):.1%})")
    print(f"  白胜     {stats['white_win']:>4}  ({win_rate(stats, 'white'):.1%})")
    print(f"  和棋     {stats['draw']:>4}")
    print(f"  满手数   {stats['max_plies']:>4}")
    print(f"  超时     {stats['timeouts']:>4}")
    print(f"  平均手数 {stats['avg_plies']:>7.1f}")
    print(f"  平均每步 {stats['avg_move_ms']:>7.3f} 毫秒"
          f"　最快 {stats['min_move_ms']:.3f} / 最慢 {stats['max_move_ms']:.3f}")


def main(name: str | None = None) -> int:
    run_dir = pick_run(name)
    if run_dir is None or not (run_dir / "games.jsonl").is_file():
        print("没有找到棋谱。先跑一遍：uv run python scripts/smoke.py 100")
        return 1

    stats = summarize(load(run_dir))
    if not stats["games"]:
        print(f"{run_dir.name} 里没有对局")
        return 1
    print_table(run_dir, stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
