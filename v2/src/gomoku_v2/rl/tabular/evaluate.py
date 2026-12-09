"""评估：让"用 Q 表下棋的一方"对随机玩家，统计胜/和/负。

用法：
    python -m gomoku_v2.rl.tabular.evaluate --run <训练目录> --games 200
不给 --run 就用空表（训练前基线）。
"""

import argparse
import random
from pathlib import Path

from gomoku_v2.rl.tabular.board3 import BLACK, WHITE, is_over, legal_moves, new_board, play, winner
from gomoku_v2.rl.tabular.greedy import choose
from gomoku_v2.rl.tabular.qtable import QTable
from gomoku_v2.rl.tabular.training import load_run


def play_one(table: QTable, rng: random.Random, policy_color: int,
             epsilon: float = 0.0):
    """下完一局，返回赢家（1 / 2 / None）。策略方只用 Q 表，对手纯随机。"""
    board = new_board()
    player = BLACK

    while not is_over(board):
        if player == policy_color:
            index, _ = choose(board, table, rng, epsilon)
        else:
            index = rng.choice(legal_moves(board))
        board = play(board, index, player)
        player = WHITE if player == BLACK else BLACK

    return winner(board)


def evaluate(table: QTable, games: int = 200, seed: int = 0,
             epsilon: float = 0.0) -> dict:
    """黑白各一半，统计策略方的胜/和/负。"""
    rng = random.Random(seed)
    wins = draws = losses = 0

    for i in range(games):
        policy_color = BLACK if i % 2 == 0 else WHITE
        champion = play_one(table, rng, policy_color, epsilon)
        if champion is None:
            draws += 1
        elif champion == policy_color:
            wins += 1
        else:
            losses += 1

    return {
        "games": games,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "win_rate": wins / games if games else 0.0,
        "draw_rate": draws / games if games else 0.0,
    }


def format_result(name: str, result: dict) -> str:
    return (f"{name:<12} {result['games']:>4} 局："
            f"胜 {result['wins']:>3} / 和 {result['draws']:>3} / 负 {result['losses']:>3}"
            f"　胜率 {result['win_rate']:.1%}　和率 {result['draw_rate']:.1%}")


def main() -> int:
    parser = argparse.ArgumentParser(description="训练前 vs 训练后，对随机玩家")
    parser.add_argument("--run", default=None, help="训练目录（含 qtable.json）；不给则用空表")
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--epsilon", type=float, default=0.0, help="评估时的探索率，默认 0")
    args = parser.parse_args()

    if args.run:
        table, meta = load_run(args.run)
        label = f"训练后({meta['games']}局)"
    else:
        table, label = QTable(), "训练前(空表)"

    result = evaluate(table, args.games, args.seed, args.epsilon)
    print(format_result(label, result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
