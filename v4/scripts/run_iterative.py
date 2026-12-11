"""命令行入口：跑 B 的迭代训练。

示例：
    cd v4
    uv run python scripts/run_iterative.py --rounds 8 --games-per-round 10
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.train.iterative import IterativeConfig, run_iterative_experiment  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Ozean-v4 迭代训练")
    parser.add_argument("--rounds", type=int, default=8)
    parser.add_argument("--games-per-round", type=int, default=10)
    parser.add_argument("--simulations", type=int, default=20)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--validation-games", type=int, default=2)
    parser.add_argument("--eval-every", type=int, default=3)
    parser.add_argument("--eval-games", type=int, default=20)
    parser.add_argument("--eval-simulations", type=int, default=20)
    parser.add_argument("--max-plies", type=int, default=225)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--init-weights", default=None, help="预训练权重路径")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    config = IterativeConfig(
        rounds=args.rounds,
        games_per_round=args.games_per_round,
        selfplay_simulations=args.simulations,
        train_epochs=args.epochs,
        batch_size=args.batch_size,
        validation_games=args.validation_games,
        validation_simulations=args.simulations,
        eval_every_rounds=args.eval_every,
        eval_games=args.eval_games,
        eval_simulations=args.eval_simulations,
        max_plies=args.max_plies,
        eval_max_plies=args.max_plies,
        patience=args.patience,
        seed=args.seed,
        init_weights=args.init_weights,
        output_dir=args.out,
    )
    result = run_iterative_experiment(config)
    print()
    print("产物目录:", result["run_dir"])
    print("完成轮数:", result["rounds_done"], "早停:", result["stopped_early"])
    print("最好 score_rate:", result["best_score_rate"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
