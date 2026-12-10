"""决策：战术护栏 + ε-greedy 选点。

和 model.py 分工：
    model  ——"这一步值多少分"（评估）
    policy ——"到底走哪一步"（决策）

决策顺序（护栏优先，见 decisions D19）：
    1. 我方有"一步成五"的点 → 直接下（不随机）
    2. 对方有"一步成五"的点 → 必须堵（不随机）
    3. 否则按 ε-greedy：以 ε 概率随机，其余挑最高分
"""

from gomoku_v2.core.result import makes_five
from gomoku_v2.features import BLACK, WHITE

DEFAULT_EPSILON = 0.2


def guard_move(board, player, moves):
    """护栏：先看能不能直接赢，再看要不要堵。

    返回：
        (row, col)  该被迫下的那一步
        None        没有立刻的胜负点，交给 ε-greedy
    """
    for move in moves:
        if makes_five(board, move, player):
            return tuple(move)

    opponent = WHITE if player == BLACK else BLACK
    for move in moves:
        if makes_five(board, move, opponent):
            return tuple(move)

    return None


def choose(model, board, player, moves, rng, epsilon: float = DEFAULT_EPSILON,
           guard: bool = True):
    """按"护栏 + ε-greedy"从 moves 里选一个落点。

    参数：
        model    LinearModel（只读）
        board    15×15 棋盘
        player   1 或 2
        moves    候选落点 [(row, col), ...]，不能为空
        rng      random.Random（固定种子 → 可复现）
        epsilon  0~1；护栏之外的探索率
        guard    是否启用战术护栏（默认开）

    返回：
        (row, col)

    异常：
        ValueError  moves 为空，或 epsilon 不在 [0, 1]
    """
    if not moves:
        raise ValueError("moves 不能为空")
    if not 0.0 <= epsilon <= 1.0:
        raise ValueError(f"epsilon 必须在 [0, 1]，收到 {epsilon}")

    if guard:
        forced = guard_move(board, player, moves)
        if forced is not None:
            return forced

    if rng.random() < epsilon:
        return tuple(rng.choice(moves))
    return model.best_move(board, player, moves)