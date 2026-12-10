"""训练：把一局的样本变成 64 个权重（双视角）的更新。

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

from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.rl.linear.model import DEFAULT_WEIGHTS, NORMALIZER
from gomoku_v2.rl.linear.scales import DEFAULT_SCALE
from gomoku_v2.rl.linear.selfplay import play_one
from gomoku_v2.rl.linear.model import LinearModel

ALPHA = 0.01

# 默认冻结的低阶特征：掩码里"我方子数 ≤ 1"的 6 个模式。
# 依据 D26：训练中这些"高频大计数"特征的权重会暴涨（w1 涨约 600 倍），
# 把战术特征（三连/四连）的相对作用淹没。冻结它们 = 保留 v1 的先验。
FROZEN_FEATURES = ()       # 归一化之后不再需要冻结（D28）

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


def update(model, samples, winner, alpha: float = ALPHA,
           frozen=FROZEN_FEATURES, scale=None) -> dict:
    """用一局的样本原地更新 model 的 64 个权重，返回本次更新统计。

    参数：
        frozen  这些下标的权重不参与更新（默认不冻结）
        scale   每个特征的典型幅度；None = 不归一化（旧行为）
    """
    if not samples:
        raise ValueError("samples 不能为空")

    frozen_set = set(frozen)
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
            if i in frozen_set:
                continue
            step = g if scale is None else g / (scale[i] * scale[i])
            weights[i] += alpha * delta * step

    model.set_weights(weights)
    change = sum(abs(new - old) for new, old in zip(weights, before))

    return {
        "updates": len(samples),
        "mean_abs_error": total_error / len(samples),
        "weight_change": change,
    }

def train(model, rng, games: int, epsilon: float | None = None,
          alpha: float = ALPHA, record_every: int = 100,
          opponent: str = "random", snapshot_every: int = 100,
          frozen=FROZEN_FEATURES, scale=None) -> dict:
    """自博弈训练 games 局，原地更新 model 的权重。

    每一局：
        1. 交替执黑/执白（避免只学会一边）
        2. 用 play_one 下一局，得到样本
        3. 用 update 回填（目标来自终局结果）
        4. 记录一次误差（每 record_every 局）

    参数：
        model         LinearModel（会被修改）
        rng           random.Random（固定种子 → 可复现）
        games         训练局数
        epsilon       None  → 用退火曲线 epsilon_at(局号)；
                      传数字 → 全程固定该探索率
        alpha         学习率
        record_every  每多少局记录一次误差（用于画训练曲线）
        opponent      对手类型：
                        "random" 纯随机（默认）
                        "frozen" 每 snapshot_every 局冻结一次自己的快照
                        "weak"   用当前自己 + ε=0.3（更弱的自己）
                        "v1lite" v1 固定权重 + 贪心一步（强而快）
        snapshot_every  "frozen" 模式下多久更新一次快照

    返回 dict：
        "games"          实际训练的局数
        "updates"        累计更新了多少条样本
        "mean_abs_error" 全程平均误差
        "epsilon_start"  第一局的探索率
        "epsilon_end"    最后一局的探索率
        "wins"           策略方赢/输/和的局数 {"win": n, "loss": n, "draw": n}
        "history"        训练曲线：[{"episode": e, "mean_abs_error": x}, ...]

    异常：
        ValueError  games <= 0 或 record_every <= 0
    """
    if opponent not in ("random", "frozen", "weak", "v1lite"):
        raise ValueError(f"未知对手类型：{opponent}")
    if games <= 0:
        raise ValueError(f"games 必须为正，收到 {games}")
    if record_every <= 0:
        raise ValueError(f"record_every 必须为正，收到 {record_every}")

    updates = 0
    error_sum = 0.0
    error_count = 0
    window_sum = 0.0
    window_count = 0
    wins = {"win": 0, "loss": 0, "draw": 0}
    history = []
    epsilon_start = None
    epsilon_end = None

    snapshot = LinearModel(model.weights) if opponent == "frozen" else None
    # v1-lite：用 v1 的固定权重 + 贪心一步（快，但比随机强得多）
    v1lite = LinearModel(DEFAULT_WEIGHTS) if opponent == "v1lite" else None

    for episode in range(games):
        current_epsilon = epsilon if epsilon is not None else epsilon_at(episode)
        if epsilon_start is None:
            epsilon_start = current_epsilon
        epsilon_end = current_epsilon

        policy_color = BLACK if episode % 2 == 0 else WHITE

        if opponent == "frozen":
            if episode % snapshot_every == 0 and episode > 0:
                snapshot.set_weights(model.weights)
            game = play_one(model, rng, current_epsilon, policy_color,
                            opponent_model=snapshot)
        elif opponent == "weak":
            game = play_one(model, rng, current_epsilon, policy_color,
                            opponent_model=model, opponent_epsilon=0.3)
        elif opponent == "v1lite":
            game = play_one(model, rng, current_epsilon, policy_color,
                            opponent_model=v1lite, opponent_epsilon=0.2)
        else:
            game = play_one(model, rng, current_epsilon, policy_color)
        stats = update(model, game["samples"], game["winner"], alpha,
                       frozen=frozen, scale=scale)

        updates += stats["updates"]
        error_sum += stats["mean_abs_error"] * stats["updates"]
        error_count += stats["updates"]
        window_sum += stats["mean_abs_error"]
        window_count += 1

        if game["winner"] is None:
            wins["draw"] += 1
        elif game["winner"] == policy_color:
            wins["win"] += 1
        else:
            wins["loss"] += 1

        if (episode + 1) % record_every == 0:
            history.append({
                "episode": episode + 1,
                "mean_abs_error": window_sum / window_count,
                "epsilon": current_epsilon,
            })
            window_sum = 0.0
            window_count = 0

    return {
        "games": games,
        "updates": updates,
        "mean_abs_error": error_sum / error_count if error_count else 0.0,
        "epsilon_start": epsilon_start,
        "epsilon_end": epsilon_end,
        "wins": wins,
        "opponent": opponent,
        "history": history,
    }
