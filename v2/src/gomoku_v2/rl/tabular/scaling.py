"""训练规模曲线：跑几档不同的训练局数，各评估一次，看胜率怎么涨。

用法：
    python -m gomoku_v2.rl.tabular.scaling
    python -m gomoku_v2.rl.tabular.scaling --sizes 500 2000 10000
"""

import argparse
import random

from gomoku_v2.rl.tabular.evaluate import evaluate
from gomoku_v2.rl.tabular.mc import train
from gomoku_v2.rl.tabular.qtable import QTable

DEFAULT_SIZES = (500, 2000, 10000, 30000)


def sweep(sizes=DEFAULT_SIZES, eval_games: int = 500, seed: int = 42) -> list[dict]:
    """对每个训练局数：训练、评估、记录一行结果。"""
    rows = []
    for games in sizes:
        table = QTable()
        train(table, random.Random(seed), games=games, epsilon=0.2)
        result = evaluate(table, games=eval_games, seed=7)
        rows.append({
            "train_games": games,
            "table_size": len(table),
            "win_rate": round(result["win_rate"], 4),
            "loss_rate": round(result["losses"] / result["games"], 4),
            "draw_rate": round(result["draw_rate"], 4),
        })
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="训练规模曲线")
    parser.add_argument("--sizes", nargs="+", type=int, default=list(DEFAULT_SIZES))
    parser.add_argument("--eval-games", type=int, default=500)
    args = parser.parse_args()

    rows = sweep(tuple(args.sizes), args.eval_games)
    print(f"{'训练局数':>8}　{'参数':>7}　{'胜率':>6}　{'负率':>6}　{'和率':>6}")
    for row in rows:
        print(f"{row['train_games']:>8}　{row['table_size']:>7}　"
              f"{row['win_rate']:>6.1%}　{row['loss_rate']:>6.1%}　{row['draw_rate']:>6.1%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
