"""engine/decode.py —— 把分数变成落点。

唯一职责：greedy / δ 截断 + softmax 抽样 / 均匀抽样。
不 import 模型，只接收"分数列表"。
"""

import math
import random


def greedy(moves, scores):
    """取最高分（同分取第一个）。"""
    if not moves:
        raise ValueError("moves 不能为空")
    best = 0
    for index in range(1, len(scores)):
        if scores[index] > scores[best]:
            best = index
    return tuple(moves[best])


def anneal(ply: int, delta_start: float = 0.15, delta_min: float = 0.04,
           delta_decay: float = 0.85,
           temperature_start: float = 0.10, temperature_min: float = 0.02,
           temperature_decay: float = 0.90):
    """返回当前手数的 (δ, T)：越往后越小，到下限为止。"""
    delta = max(delta_min, delta_start * delta_decay ** ply)
    temperature = max(temperature_min, temperature_start * temperature_decay ** ply)
    return delta, temperature


def sample(moves, scores, delta: float, temperature: float, rng):
    """在 δ 邻域内按 exp(score/T) 抽样。"""
    if not moves:
        raise ValueError("moves 不能为空")
    best = max(scores)
    kept = [(move, score) for move, score in zip(moves, scores) if score >= best - delta]
    weights = [math.exp((score - best) / max(temperature, 1e-9)) for _, score in kept]
    total = sum(weights)
    if total <= 0:
        return greedy(moves, scores)

    threshold = rng.random() * total
    running = 0.0
    for (move, _), weight in zip(kept, weights):
        running += weight
        if running >= threshold:
            return tuple(move)
    return tuple(kept[-1][0])


def uniform(moves, rng):
    """等概率抽一个。"""
    if not moves:
        raise ValueError("moves 不能为空")
    return tuple(rng.choice(list(moves)))
