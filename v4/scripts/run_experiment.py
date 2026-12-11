"""命令行入口：跑一次 P7 完整实验。

示例：
    cd v4
    $env:PYTHONPATH = "src"
    uv run python scripts/run_experiment.py --games 5 --epochs 8
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.train.experiment import ExperimentConfig, run_experiment  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Ozean-v4 完整实验")
    parser.add_argument("--games", type=int, default=5, help="自博弈局数")
    parser.add_argument("--simulations", type=int, default=5, help="自博弈每步模拟数")
    parser.add_argument("--epochs", type=int, default=8, help="训练 epoch")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--eval-games", type=int, default=4)
    parser.add_argument("--eval-simulations", type=int, default=5)
    parser.add_argument("--max-plies", type=int, default=225)
    parser.add_argument("--eval-max-plies", type=int, default=225)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    config = ExperimentConfig(
        selfplay_games=args.games,
        selfplay_simulations=args.simulations,
        train_epochs=args.epochs,
        batch_size=args.batch_size,
        eval_games=args.eval_games,
        eval_simulations=args.eval_simulations,
        max_plies=args.max_plies,
        eval_max_plies=args.eval_max_plies,
        seed=args.seed,
        output_dir=args.out,
    )
    result = run_experiment(config)
    print()
    print("产物目录:", result["run_dir"])
    print("样本数:", result["samples"], " 完成局数:", result["finished_games"])
    print("训练前:", result["before"]["wins"], "胜",
          result["before"]["losses"], "负",
          result["before"]["draws"], "和")
    print("训练后:", result["after"]["wins"], "胜",
          result["after"]["losses"], "负",
          result["after"]["draws"], "和")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
