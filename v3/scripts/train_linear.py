"""训练线性模型。

用法：
    uv run python scripts/train_linear.py --games 100 --eval-games 20
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "v3" / "src"))

from gomoku3.train.linear import train  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="训练 v3 线性模型")
    parser.add_argument("--games", type=int, default=1200)
    parser.add_argument("--alpha", type=float, default=0.01)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--snapshot-every", type=int, default=100)
    parser.add_argument("--eval-games", type=int, default=100)
    parser.add_argument("--accept-games", type=int, default=300)
    parser.add_argument("--no-early-stop", action="store_true")
    parser.add_argument("--opponent", choices=("self", "teacher"), default="self")
    parser.add_argument("--teacher-budget-ms", type=int, default=2000)
    parser.add_argument("--teacher-max-depth", type=int, default=6)
    parser.add_argument("--teacher-epsilon", type=float, default=0.0)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    result = train(
        games=args.games,
        alpha=args.alpha,
        seed=args.seed,
        snapshot_every=args.snapshot_every,
        eval_games=args.eval_games,
        accept_games=args.accept_games,
        early_stop=not args.no_early_stop,
        opponent=args.opponent,
        teacher_budget_ms=args.teacher_budget_ms,
        teacher_max_depth=args.teacher_max_depth,
        teacher_epsilon=args.teacher_epsilon,
        out_dir=args.out,
    )
    print()
    print("产物目录:", result["run_dir"])
    print("最好胜率:", result["config"]["best_win_rate"])
    print("完成局数:", result["config"]["episodes_done"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
