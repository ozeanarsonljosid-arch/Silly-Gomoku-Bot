"""命令行入口：KataGo-Gomoku 蒸馏预训练。

示例：
    cd v4
    uv run python scripts/run_katago_pretrain.py --shards 4 --limit-per-shard 3000
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.train.katago_pretrain import (  # noqa: E402
    KatagoPretrainConfig,
    run_katago_pretrain,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="KataGo-Gomoku 蒸馏预训练")
    parser.add_argument("--shards", type=int, default=10)
    parser.add_argument("--val-shards", type=int, default=2)
    parser.add_argument("--arch", choices=("small", "large"), default="small")
    parser.add_argument("--limit-per-shard", type=int, default=4000)
    parser.add_argument("--offset-per-shard", type=int, default=0)
    parser.add_argument("--init-weights", default=None)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--tactical-simulations", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    config = KatagoPretrainConfig(
        shards=args.shards,
        val_shards=args.val_shards,
        model_arch=args.arch,
        offset_per_shard=args.offset_per_shard,
        limit_per_shard=args.limit_per_shard,
        init_weights=args.init_weights,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        tactical_simulations=args.tactical_simulations,
        seed=args.seed,
        output_dir=args.out,
    )
    result = run_katago_pretrain(config)
    print()
    print("产物:", result["run_dir"])
    print("train/val:", result["train_samples"], "/", result["val_samples"])
    print("val before:", result["before_val"])
    print("val after :", result["after_val"])
    print("tactical  :", result["after_tactical"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
