"""决策：战术护栏 + ε-greedy 选点。

和 model.py 分工：
    model  ——"这一步值多少分"（评估）
    policy ——"到底走哪一步"（决策）

决策顺序（护栏优先，见 decisions D19）：
    1. 我方有"一步成五"的点 → 直接下（不随机）
    2. 对方有"一步成五"的点 → 必须堵（不随机）
    3. 否则按 ε-greedy：以 ε 概率随机，其余挑最高分
"""

import math

from gomoku_v2.core.result import makes_five
from gomoku_v2.features import BLACK, WHITE

DEFAULT_EPSILON = 0.2

# 实战抽样两档（见 decisions D19）：
#   开局（我们的前 OPENING_PLIES 手）更随机；中盘起收紧
OPENING_PLIES = 2
OPENING_TEMPERATURE = 0.10
OPENING_GAP = 0.15
DEFAULT_TEMPERATURE = 0.02
DEFAULT_GAP = 0.05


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

def sample_params(ply=None):
    """按"我们的第几手"给出抽样参数 (temperature, gap)。

    ply=None      → 中盘参数（默认，严格）
    ply < 2       → 开局参数（更随机）
    """
    if ply is not None and ply < OPENING_PLIES:
        return OPENING_TEMPERATURE, OPENING_GAP
    return DEFAULT_TEMPERATURE, DEFAULT_GAP


def choose_soft(model, board, player, moves, rng,
                temperature: float | None = None,
                gap: float | None = None, ply=None, guard: bool = True):
    """实战用：护栏 → Q 差距截断 → 按 softmax 抽样。

    参数：
        temperature  softmax 温度；越小越接近贪心
        gap          只保留 Q ≥ Qmax − gap 的候选（不选"明显更差"的棋）

    返回：
        (row, col)
    """
    if not moves:
        raise ValueError("moves 不能为空")

    default_temperature, default_gap = sample_params(ply)
    if temperature is None:
        temperature = default_temperature
    if gap is None:
        gap = default_gap

    if temperature <= 0:
        raise ValueError(f"temperature 必须为正，收到 {temperature}")
    if gap < 0:
        raise ValueError(f"gap 不能为负，收到 {gap}")

    if guard:
        forced = guard_move(board, player, moves)
        if forced is not None:
            return forced

    values = model.scores(board, player, moves)
    scored = list(zip(values, moves))
    best = max(value for value, _ in scored)
    kept = [(value, move) for value, move in scored if value >= best - gap]

    top = max(value for value, _ in kept)
    weights = [math.exp((value - top) / temperature) for value, _ in kept]
    total = sum(weights)
    target = rng.random() * total

    cumulative = 0.0
    for weight, (_, move) in zip(weights, kept):
        cumulative += weight
        if target <= cumulative:
            return tuple(move)
    return tuple(kept[-1][1])
