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

ALPHA = 0.01


def sample_target(winner, player) -> float:
    """这一步棋的结果标签 z。

    参数：
        winner  1 / 2 / None
        player  这一手是谁走的（1 或 2）

    返回：
        +1  赢家走的
        -1  输家走的
         0  和棋
    """
    raise NotImplementedError("S21.1b 实现")


def update(model, samples, winner, alpha: float = ALPHA) -> dict:
    """用一局的样本原地更新 model 的 32 个权重。

    参数：
        model    LinearModel（会被修改）
        samples  列表 [(features, player), ...]；
                 features 长度 32，player 是走这手的一方
        winner   1 / 2 / None
        alpha    学习率（默认 0.01）

    返回 dict：
        "updates"        更新了多少条样本
        "mean_abs_error" 更新前 |δ| 的平均值（越大说明"学得越多"）
        "weight_change"  本次更新所有权重变化量绝对值之和

    异常：
        ValueError  samples 为空
    """
    raise NotImplementedError("S21.1b 实现")
