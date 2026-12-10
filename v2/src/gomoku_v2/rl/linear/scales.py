"""特征尺度：每个特征"典型有多大"（用于归一化更新）。

为什么需要（decisions D27/D28）：
    q = 特征值 / 572 之后，不同模式的典型大小差 4 个数量级：
        0 子窗口 ≈ 0.32，4 子窗口 ≈ 0.0006
    同一个学习率下，更新量正比于特征大小 → 稀疏但关键的特征几乎学不动。

定义：
    scale[i] = 在一批随机对局里，特征 i 的平均绝对值
    更新时用 w[i] += α·δ·g[i] / scale[i]²
    → 每个特征对 Q 的影响被拉到同一量级

数值来源：60 局随机走子的 6199 个样本（见 make_scale.py）。
下限：0.005（约等于"2 颗子"的量级），防止极稀疏特征除出天文数字。
"""

import random

from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.result import is_over
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.features import FEATURE_SIZE, PATTERNS, move_features

# 由 ruff/手工确认过的实测值（保留 6 位小数）
DEFAULT_SCALE = (
    0.317404, 0.028202, 0.028866, 0.029170, 0.028202, 0.028866,
    0.029170, 0.028202, 0.028866, 0.029170, 0.028202, 0.028866,
    0.029170, 0.028202, 0.028866, 0.029170, 0.028202, 0.028866,
    0.029170, 0.028202, 0.028866, 0.029170, 0.028202, 0.028866,
    0.029170, 0.028202, 0.028866, 0.029170, 0.028202, 0.028866,
    0.029170, 0.005000,
)

SCALE_FLOOR = 0.005

# v2 是 64 维：对方视角的分布与我方同构，先直接复制（后续可实测）
DEFAULT_SCALE = DEFAULT_SCALE + DEFAULT_SCALE


def estimate_feature_scale(games: int = 60, seed: int = 0) -> tuple:
    """跑一批随机对局，统计每个特征 / 572 后的平均绝对值。"""
    rng = random.Random(seed)
    totals = [0.0] * FEATURE_SIZE
    count = 0
    position = new_game()
    done = 0

    while done < games:
        options = candidates(position.board, 3)
        if not options or is_over(position):
            position = new_game()
            done += 1
            continue
        move = rng.choice(options)
        features = move_features(position.board, move, position.turn)
        for i, value in enumerate(features):
            totals[i] += abs(value) / 572.0
        count += 1
        position = play(position, move)

    return tuple(max(SCALE_FLOOR, total / count) for total in totals)
