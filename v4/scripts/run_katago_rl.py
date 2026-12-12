"""命令行入口：KataGo 预训练之后的自博弈 + KL + 回放。

示例：
    cd v4
    uv run python scripts/run_katago_rl.py \
      --init-weights runs/katago/ref-20x4000/weights.pt \
      --rounds 2 --games-per-round 5 --simulations 100
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.train.katago_rl import KatagoRLConfig, run_katago_rl  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="KataGo 预训练 + KL 混合训练")
    parser.add_argument("--init-weights", required=True)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--games-per-round", type=int, default=5)
    parser.add_argument("--simulations", type=int, default=100)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--train-epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--kl-beta", type=float, default=0.2)
    parser.add_argument("--katago-fraction", type=float, default=0.25)
    parser.add_argument("--katago-shards", type=int, default=2)
    parser.add_argument("--katago-limit", type=int, default=2000)
    parser.add_argument("--val-shards", type=int, default=2)
    parser.add_argument("--tactical-simulations", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    config = KatagoRLConfig(
        rounds=args.rounds,
        games_per_round=args.games_per_round,
        selfplay_simulations=args.simulations,
        selfplay_workers=args.workers,
        train_epochs=args.train_epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        kl_beta=args.kl_beta,
        katago_fraction=args.katago_fraction,
        katago_shards=args.katago_shards,
        katago_limit_per_shard=args.katago_limit,
        val_shards=args.val_shards,
        tactical_simulations=args.tactical_simulations,
        seed=args.seed,
        init_weights=args.init_weights,
        output_dir=args.out,
    )
    result = run_katago_rl(config)
    print()
    print("产物:", result["run_dir"])
    print("用时:", result["seconds"], "秒")
    for item in result["history"]:
        print(
            "round", item["round"],
            "val_p", round(item["val"]["policy_loss"], 4),
            "val_v", round(item["val"]["value_loss"], 4),
            "kl", round(item["train"]["kl"], 4),
            "bare", item["tactical"]["bare"]["passed"], "/8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
