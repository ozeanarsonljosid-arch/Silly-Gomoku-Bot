"""训练：把一局的样本变成 32 个权重的更新。

分工：
    selfplay.play_one  —— 下一局、产样本
    train.update       —— 用样本改权重（本文件）
    train.train        —— 把上面两件事循环起来（S21.2 再写）

公式（见 docs/model/formulas.tex）：
    g  = f / 572
    Q  = w · g
    δ  = z − Q
    w ← w + α δ g
"""

from gomoku_v2.rl.linear.model import NORMALIZER

ALPHA = 0.01

# ε 退火（见 decisions D19）：前期多探索，后期收敛
EPSILON_START = 0.2
EPSILON_MIN = 0.01
EPSILON_DECAY = 0.999


def epsilon_at(episode: int) -> float:
    """第 episode 局（从 0 数）的探索率。

    参数：
        episode  已经下了多少局

    返回：
        max(EPSILON_MIN, EPSILON_START × EPSILON_DECAY^episode)
    """
    return max(EPSILON_MIN, EPSILON_START * (EPSILON_DECAY ** episode))


def sample_target(winner, player) -> float:
    """这一步棋的结果标签 z：赢家 +1、输家 −1、和棋 0。"""
    if winner is None:
        return 0.0
    return 1.0 if winner == player else -1.0


def update(model, samples, winner, alpha: float = ALPHA) -> dict:
    """用一局的样本原地更新 model 的 32 个权重，返回本次更新统计。"""
    if not samples:
        raise ValueError("samples 不能为空")

    before = model.weights
    weights = list(before)
    total_error = 0.0

    for features, player in samples:
        target = sample_target(winner, player)
        gradient = [value / NORMALIZER for value in features]
        q = sum(w * g for w, g in zip(weights, gradient))
        delta = target - q
        total_error += abs(delta)
        for i, g in enumerate(gradient):
            weights[i] += alpha * delta * g

    model.set_weights(weights)
    change = sum(abs(new - old) for new, old in zip(weights, before))

    return {
        "updates": len(samples),
        "mean_abs_error": total_error / len(samples),
        "weight_change": change,
    }