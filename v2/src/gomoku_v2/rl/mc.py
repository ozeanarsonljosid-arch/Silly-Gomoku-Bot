"""蒙特卡洛回填：下完一整局，把输赢分给走过的每一步。

只做两件事：
    play_game  两个 ε-greedy 对下，记下轨迹
    backfill   用整局结果更新轨迹上每一步的 Q 值
"""

import random

from gomoku_v2.rl.board3 import (
    BLACK,
    WHITE,
    is_over,
    new_board,
    play,
    winner,
)
from gomoku_v2.rl.greedy import choose, move_key
from gomoku_v2.rl.qtable import QTable

ALPHA = 0.5


def play_game(table: QTable, rng: random.Random, epsilon: float = 0.2,
              stats=None) -> dict:
    """下完一整局，返回 {board, winner, trajectory}。

    trajectory 里是 (Q 表键, 走这步的一方)，顺序就是落子顺序。
    """
    board = new_board()
    player = BLACK
    trajectory = []

    while not is_over(board):
        index, explored = choose(board, table, rng, epsilon)
        if stats is not None:
            stats.record(explored)
        trajectory.append((move_key(board, index), player))
        board = play(board, index, player)
        player = WHITE if player == BLACK else BLACK

    return {"board": board, "winner": winner(board), "trajectory": trajectory}


def backfill(table: QTable, trajectory: list, champion, alpha: float = ALPHA) -> int:
    """按整局结果更新每一步，返回更新了多少步。

    赢的一方的每一步 → 目标 +1；输的一方 → 目标 −1；和棋 → 目标 0。
    """
    updated = 0
    for key, player in trajectory:
        if champion is None:
            target = 0.0
        else:
            target = 1.0 if champion == player else -1.0
        table.set(key, table.get(key) + alpha * (target - table.get(key)))
        updated += 1
    return updated


def play_and_learn(table: QTable, rng: random.Random, epsilon: float = 0.2,
                   stats=None, alpha: float = ALPHA) -> dict:
    """下一局并立即回填——训练循环的最小单元。"""
    game = play_game(table, rng, epsilon, stats)
    backfill(table, game["trajectory"], game["winner"], alpha)
    if stats is not None:
        stats.end_game()
    return game
