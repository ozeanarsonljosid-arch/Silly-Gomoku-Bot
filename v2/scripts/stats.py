"""打印某一批棋谱的统计表。

用法：
    uv run python scripts/stats.py            # 最近一次运行
    uv run python scripts/stats.py 2026-12-08-192207
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.stats import format_table, summarize
from gomoku_v2.arena.store import load

RUNS = Path(__file__).resolve().parents[1] / "runs"


def pick_run(name: str | None) -> Path | None:
    if name:
        return RUNS / name
    folders = sorted((p for p in RUNS.glob("*") if p.is_dir() and not p.name.startswith("_")),
                     reverse=True)
    return folders[0] if folders else None


def main(name: str | None = None) -> int:
    run_dir = pick_run(name)
    if run_dir is None or not (run_dir / "games.jsonl").is_file():
        print("没有找到棋谱。先跑一遍：uv run python scripts/smoke.py 100")
        return 1

    stats = summarize(load(run_dir))
    if not stats["games"]:
        print(f"{run_dir.name} 里没有对局")
        return 1
    print(format_table(stats, f"运行 {run_dir.name}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else None))
