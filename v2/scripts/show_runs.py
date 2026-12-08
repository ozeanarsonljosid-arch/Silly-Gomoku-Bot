"""看 runs/ 下的运行记录：每次运行几局、胜负分布、平均手数。

用法：
    uv run python scripts/show_runs.py
"""

import json
import sys
from collections import Counter
from pathlib import Path

RUNS = Path(__file__).resolve().parents[1] / "runs"


def summarize(folder: Path) -> str:
    target = folder / "games.jsonl"
    if not target.is_file():
        return f"{folder.name}  （没有 games.jsonl）"

    rows = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines() if line]
    if not rows:
        return f"{folder.name}  （空文件）"

    results = Counter(row["result"] for row in rows)
    timeouts = sum(1 for row in rows if row.get("timed_out"))
    average = sum(row["plies"] for row in rows) / len(rows)
    return (
        f"{folder.name}  {len(rows):>4} 局"
        f"  平均 {average:>5.1f} 手"
        f"  黑胜 {results['black_win']:>3}"
        f"  白胜 {results['white_win']:>3}"
        f"  和 {results['draw']:>2}"
        f"  超时 {timeouts:>2}"
    )


def main(limit: int = 10) -> int:
    folders = sorted((p for p in RUNS.glob("*") if p.is_dir() and not p.name.startswith("_")),
                     reverse=True)
    if not folders:
        print("runs/ 下还没有运行记录。先跑：uv run python scripts/smoke.py 100")
        return 1

    print(f"共 {len(folders)} 次运行，最近 {min(limit, len(folders))} 次：")
    for folder in folders[:limit]:
        print("  " + summarize(folder))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
