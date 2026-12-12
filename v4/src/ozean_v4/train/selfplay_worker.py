"""单个自博弈 worker 的命令行入口。

父进程通过 subprocess 启动多个这个脚本；
每个 worker 把样本 pickle 到自己的文件，
避免依赖 multiprocessing 的命名管道。
"""

from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]     # v4/
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.train.parallel_selfplay import SelfPlayTask, _play_games  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", required=True)
    parser.add_argument("--games", type=int, required=True)
    parser.add_argument("--simulations", type=int, required=True)
    parser.add_argument("--max-plies", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    samples = _play_games(SelfPlayTask(
        weights_path=args.weights,
        games=args.games,
        simulations=args.simulations,
        max_plies=args.max_plies,
        seed=args.seed,
    ))

    payload = pickle.dumps(samples)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(payload)
    else:
        # 通过 stdout 返回样本，避免子进程写文件时受目录权限影响。
        sys.stdout.buffer.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
