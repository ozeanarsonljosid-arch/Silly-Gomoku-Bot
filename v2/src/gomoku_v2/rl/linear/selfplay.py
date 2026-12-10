"""15×15 自博弈：让"线性模型"和对手下完一局，并把训练样本记下来。

只负责"跑一局 + 记样本"，不负责更新权重（那是 train.py）。

规则用 core（D16 允许实验室借用产品）：
    new_game() / play(pos, move) / legal_moves(pos) / is_over / winner
"""

import random

from gomoku_v2.core.position import BLACK
from gomoku_v2.core.result import is_over, winner
from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.features import move_features
from gomoku_v2.rl.linear.policy import choose

DEFAULT_EPSILON = 0.2

BLACK, WHITE = 1, 2


def play_one(model, rng: random.Random, epsilon: float = DEFAULT_EPSILON,
             policy_color: int = BLACK, opponent_model=None,
             opponent_epsilon: float = 0.0) -> dict:
    """下完一局，返回终局与训练样本。

    对局双方：
        · policy_color 一方 —— 用 model 打分，按 ε-greedy 选点
        · 另一方           —— 纯随机（在合法落点里等概率挑）

    参数：
        model         LinearModel 实例（只读，不会被修改）
        rng           random.Random，控制随机性（固定种子可复现）
        epsilon       策略方的探索率；0 = 纯贪心，1 = 纯随机
        policy_color  策略方执黑(1)还是执白(2)
        opponent_model   对手用的 LinearModel；None = 纯随机对手
        opponent_epsilon 对手的探索率（对手也开护栏）

    返回 dict：
        "board"    终局棋盘（15×15 的 tuple of tuples，0/1/2）
        "winner"   1 / 2 / None（和棋）
        "moves"    这一局的落子顺序 [(row, col), ...]
        "samples"  只记策略方走过的每一步：(features, player)
    """
    position = new_game()
    samples = []
    moves = []

    while not is_over(position):
        player = position.turn
        options = candidates(position.board, radius=3)

        if player == policy_color:
            move = choose(model, position.board, player, options, rng, epsilon)
            samples.append((move_features(position.board, move, player), player))
        elif opponent_model is None:
            move = rng.choice(options)
        else:
            move = choose(opponent_model, position.board, player, options,
                          rng, opponent_epsilon)

        moves.append(move)
        position = play(position, move)

    return {
        "board": position.board,
        "winner": winner(position),
        "moves": moves,
        "samples": samples,
    }
