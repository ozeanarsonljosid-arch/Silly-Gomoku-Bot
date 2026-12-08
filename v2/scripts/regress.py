"""回归跑分：读局面文件，让 SearchPlayer 作答，打印通过/失败。

用法：
    uv run python scripts/regress.py              # 跑全部 20 条
    uv run python scripts/regress.py --only win-row   # 只跑一条
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.regression import check, load_cases, summary
from gomoku_v2.bots.search_player import SearchPlayer

POSITIONS = Path(__file__).resolve().parents[1] / "tests" / "positions.jsonl"


def main(only: str | None = None, depth: int = 2) -> int:
    cases = load_cases(POSITIONS)
    if only:
        cases = [case for case in cases if case.id == only]
        if not cases:
            print(f"没有这个 id: {only}")
            return 2

    player = SearchPlayer(time_limit_ms=None, depth=depth)
    outcomes = check(cases, player)

    print(summary(outcomes))
    return 0 if all(item.ok for item in outcomes) else 1


if __name__ == "__main__":
    only_id = None
    if "--only" in sys.argv:
        only_id = sys.argv[sys.argv.index("--only") + 1]
    raise SystemExit(main(only_id))
