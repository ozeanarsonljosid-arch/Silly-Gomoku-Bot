"""棋手登记处：网页/脚本想换对手，只改这一支。

怎么换模型（唯一要记住的事）：
    把下面的 DEFAULT_BOT 改成 "random" / "v1" / "linear" 之一。
    其他代码不需要动。

新增一个棋手：
    1. 写一个 Player 子类；
    2. 在 AVAILABLE 里加名字；
    3. 在 make_bot 里加一个分支；
    4. （可选）在 LABELS 里加中文名。
"""

import random

from gomoku_v2.bots.linear_search_player import DEFAULT_WEIGHTS_PATH, LinearSearchPlayer
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.bots.search_player import SearchPlayer

# ════════════════════════════════════════════════════════════════════
#  ★ 只改这一行就能换网页对手。字符串与模型的对应关系：
#
#    "linear"  →  v2 线性评估 + 搜索
#                  · 64 维双视角特征（自己 32 + 对方 32）
#                  · 权重 = bots/weights/linear-v2-default.json
#                    （v1 手调权重的对称形式，未训练）
#                  · negamax + α-β + Zobrist/置换表 + 迭代加深（≤5 层）
#                  · 每步约 2 秒
#
#    "v1"      →  v1 引擎（冻结的旧版，v1/search.py）
#                  · negamax + α-β + 残局精确解
#                  · 5 秒预算 / 5 层上限（与 v1 网页端一致）
#
#    "random"  →  随机玩家
#                  · 在半径 3 的候选点里等概率挑一个
#                  · 最弱，只用于调试/对照
#
DEFAULT_BOT = "linear"
# ════════════════════════════════════════════════════════════════════

# 合法名字；顺序只影响将来下拉框的排列
# random = 随机玩家 | v1 = v1 引擎 | linear = v2 线性评估 + 搜索
AVAILABLE = ("random", "v1", "linear")

LABELS = {
    "random": "随机玩家",
    "v1": "v1 引擎（5 秒 / 5 层）",
    "linear": "v2 线性评估 + 搜索（2 秒）",
}

# 网页上的 v1 引擎：5 秒预算、5 层上限（与 v1 网页端一致）
V1_TIME_MS = 5000
V1_MAX_DEPTH = 5

# v2 线性搜索棋手：2 秒预算、迭代加深到 5 层
LINEAR_TIME_MS = 2000
LINEAR_MAX_DEPTH = 5

# "greedy"  = 永远下搜索最好的那一步（可复现）
# "softmax" = 在搜索分值接近的几步里按 δ/T 退火抽样（开局有变化）
LINEAR_SELECTION = "softmax"


def make_bot(name: str):
    """按名字造一个 bot；名字不认识返回 None，由调用方给 400。"""
    if name == "random":
        return RandomPlayer()
    if name == "v1":
        return SearchPlayer(time_limit_ms=V1_TIME_MS, max_depth=V1_MAX_DEPTH)
    if name == "linear":
        return LinearSearchPlayer(
            DEFAULT_WEIGHTS_PATH,
            max_depth=LINEAR_MAX_DEPTH,
            time_limit_ms=LINEAR_TIME_MS,
            use_tt=True,
            quiescence=True,
            leaf_mode="static",
            search_radius=2,
            name="linear-v2",
            selection=LINEAR_SELECTION,
            rng=random.Random(),
        )
    return None


def labels() -> dict:
    """给网页下拉框用的 {名字: 中文标签}。"""
    return dict(LABELS)
