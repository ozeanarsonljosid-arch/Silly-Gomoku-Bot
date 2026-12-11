"""v3 Agent 与 v2 搜索棋手对打，验证"结构对齐后强度是否复现"。

用法（在 v3 目录下）：
    $env:PYTHONPATH = "src"
    uv run python scripts/validate_v2.py [局数] [每步毫秒]

说明：
· 双方使用同一套 64 维权重（v1 对称初值）；
· 双方都是 greedy（关掉抽样），保证比的是搜索而不是随机性；
· 随机开局（前两手中心 3×3），奇偶交替黑白；
· v2 的 Position 与 v3 不同，用一个很薄的适配器转换。
"""

import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "v3" / "src"))
sys.path.insert(0, str(ROOT / "v2" / "src"))

from gomoku3.models.linear.model import LinearModel          # noqa: E402
from gomoku3.players.agent import Agent                       # noqa: E402
from gomoku3.play import play_match                           # noqa: E402

from gomoku_v2.bots.linear_search_player import LinearSearchPlayer  # noqa: E402
from gomoku_v2.core.position import Position as V2Position           # noqa: E402
from gomoku_v2.rl.linear.model import DEFAULT_WEIGHTS as V2_WEIGHTS  # noqa: E402

OUT_DIR = ROOT / "v3" / "runs" / "validate_v2"


class V2Adapter:
    """把 v3 的局面翻译成 v2 的 Position，再交给 v2 棋手。"""

    name = "v2-linear"

    def __init__(self, budget_ms: int, max_depth: int) -> None:
        self.inner = LinearSearchPlayer(
            list(V2_WEIGHTS),
            max_depth=max_depth,
            time_limit_ms=budget_ms,
            use_tt=True,
            quiescence=True,
            leaf_mode="static",
            search_radius=2,
            selection="greedy",
            name="v2-linear",
        )

    def choose(self, position):
        translated = V2Position(
            board=position.board,
            turn=position.turn,
            last_move=position.last_move,
        )
        return self.inner.choose(translated)


def main() -> int:
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    budget = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    max_depth = 5

    v3_player = Agent(
        LinearModel(), "search",
        budget_ms=budget, max_depth=max_depth,
        sample_search=False, rng=random.Random(1),
    )
    v2_player = V2Adapter(budget, max_depth)

    print(f"v3 vs v2：{games} 局，每步 {budget} ms，最大 {max_depth} 层，随机开局")
    started = time.perf_counter()
    summary = play_match(
        v3_player, v2_player,
        games=games,
        opening_random=True,
        rng=random.Random(2026),
        move_limit=120.0,
    )
    elapsed = time.perf_counter() - started

    print()
    print(f"结果：胜 {summary['wins']} / 负 {summary['losses']} / 和 {summary['draws']}")
    print(f"耗时：{elapsed:.1f} 秒")

    run_dir = OUT_DIR / time.strftime("%Y-%m-%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    payload = {"summary": summary, "budget_ms": budget, "max_depth": max_depth,
               "elapsed_seconds": round(elapsed, 1)}
    (run_dir / "result.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"记录：{run_dir / 'result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
