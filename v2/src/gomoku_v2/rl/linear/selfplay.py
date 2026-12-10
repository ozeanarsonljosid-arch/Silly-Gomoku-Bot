"""15×15 自博弈：让"线性模型"和对手下完一局，并把训练样本记下来。

只负责"跑一局 + 记样本"，不负责更新权重（那是 train.py）。

规则用 core（D16 允许实验室借用产品）：
    new_game() / play(pos, move) / legal_moves(pos) / is_over / winner
"""

from gomoku_v2.core.position import BLACK

DEFAULT_EPSILON = 0.2


def play_one(model, rng, epsilon: float = DEFAULT_EPSILON,
             policy_color: int = BLACK) -> dict:
    """下完一局，返回终局与训练样本。

    对局双方：
        · policy_color 一方 —— 用 model 打分，按 ε-greedy 选点
        · 另一方           —— 纯随机（在合法落点里等概率挑）

    参数：
        model         LinearModel 实例（只读，不会被修改）
        rng           random.Random，控制随机性（固定种子可复现）
        epsilon       策略方的探索率；0 = 纯贪心，1 = 纯随机
        policy_color  策略方执黑(1)还是执白(2)

    返回 dict：
        "board"    终局棋盘（15×15 的 tuple of tuples，0/1/2）
        "winner"   1 / 2 / None（和棋）
        "moves"    这一局的落子顺序 [(row, col), ...]
        "samples"  训练样本，只记策略方走过的每一步：
                   列表元素为 (features, player)
                     · features  长度 6 的 tuple，落子前算好的 f(s, a)
                     · player    1 或 2，这一手是谁走的
                   （对手的步不记——我们只学自己的决策）
    """
    raise NotImplementedError("S20.3b 实现")
