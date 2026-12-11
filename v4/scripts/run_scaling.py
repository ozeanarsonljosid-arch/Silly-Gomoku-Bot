"""命令行入口：搜索预算 scaling。

示例：
    cd v4
    uv run python scripts/run_scaling.py --simulations 10,50,100,300
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.scaling import SearchScalingConfig, run_search_scaling, summarize  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Ozean-v4 搜索预算 scaling")
    parser.add_argument(
        "--simulations",
        default="10,50,100,300",
        help="逗号分隔的模拟数，例如 10,50,100,300",
    )
    parser.add_argument("--weights", default=None, help="权重文件；默认用 settings 解析")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    values = tuple(int(part) for part in args.simulations.split(",") if part.strip())
    config = SearchScalingConfig(
        simulations=values,
        weights_path=args.weights,
        seed=args.seed,
        output_dir=args.out,
    )
    payload = run_search_scaling(config)
    print()
    print("权重:", payload["weights"])
    print(summarize(payload))
    print("产物:", config.output_dir or "runs/scaling/<时间戳>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
