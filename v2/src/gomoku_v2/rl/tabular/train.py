"""训练入口：python -m gomoku_v2.rl.tabular.train 500

跑完把参数存进 runs/rl/tabular/<时间戳>/，并打印一份小结。
"""

import argparse

from gomoku_v2.rl.tabular.training import train_and_save


def main() -> int:
    parser = argparse.ArgumentParser(description="3×3 表格 RL 训练")
    parser.add_argument("games", nargs="?", type=int, default=10000)
    parser.add_argument("--epsilon", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=None, help="指定输出目录（默认 runs/rl/tabular/<时间戳>）")
    args = parser.parse_args()

    meta = train_and_save(args.games, args.epsilon, args.seed, args.out)

    wins = meta["wins"]
    print(f"训练 {meta['games']} 局（ε={meta['epsilon']}，seed={meta['seed']}）")
    print(f"  参数条目：{meta['table_size']}")
    print(f"  胜负：黑 {wins.get('1', 0)} / 白 {wins.get('2', 0)} / 和 {wins.get('None', 0)}")
    print(f"  探索：{meta['explored']} / {meta['steps']} 步（{meta['ratio']:.1%}）")
    print(f"  已写入：{meta['run_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
