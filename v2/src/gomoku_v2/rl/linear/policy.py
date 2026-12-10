"""决策：ε-greedy 选点。

和 model.py 分工：
    model  ——"这一步值多少分"（评估）
    policy ——"到底走哪一步"（决策：偶尔随机，多数时候挑最高分）

搜索型 bot 只需要 model.score；自博弈与评估脚本需要 policy.choose。
"""

DEFAULT_EPSILON = 0.2


def choose(model, board, player, moves, rng, epsilon: float = DEFAULT_EPSILON):
    """按 ε-greedy 从 moves 里选一个落点。

    参数：
        model    LinearModel（只用它的 best_move / score，不会改它）
        board    15×15 棋盘
        player   1 或 2
        moves    候选落点 [(row, col), ...]，不能为空
        rng      random.Random（固定种子 → 可复现）
        epsilon  0~1；以该概率随机挑，否则挑评分最高的

    返回：
        (row, col)

    异常：
        ValueError  moves 为空，或 epsilon 不在 [0, 1]
    """
    if not moves:
        raise ValueError("moves 不能为空")
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError(f"epsilon 必须在 [0, 1]，收到 {epsilon}")

    if rng.random() < epsilon:
        return tuple(rng.choice(moves))
    return model.best_move(board, player, moves)
