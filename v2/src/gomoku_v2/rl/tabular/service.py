"""网页沙盘的后端：持有 Q 表与随机数，提供"走一局 / 训练 / 重置 / 状态"。

纯逻辑，不碰 HTTP；服务器只是把请求转成这里的调用。
"""

import random
from collections import deque

from gomoku_v2.rl.tabular.explore import ExploreStats
from gomoku_v2.rl.tabular.mc import play_and_learn
from gomoku_v2.rl.tabular.qtable import QTable

DEFAULT_EPSILON = 0.2
RECENT = 10


def new_context(epsilon: float = DEFAULT_EPSILON, seed: int = 0) -> dict:
    """空白沙盘：空表 + 固定种子的随机数。"""
    return {
        "table": QTable(),
        "rng": random.Random(seed),
        "epsilon": epsilon,
        "games": 0,
        "stats": ExploreStats(),
        "recent": deque(maxlen=RECENT),
    }


def snapshot(context: dict) -> dict:
    """给前端看的当前状态（不含本次棋盘）。"""
    stats = context["stats"]
    return {
        "games": context["games"],
        "table_size": len(context["table"]),
        "epsilon": context["epsilon"],
        "steps": stats.steps,
        "explored": stats.explored,
        "ratio": round(stats.ratio(), 4),
        "recent": list(context["recent"]),
    }


def _play_one(context: dict) -> dict:
    game = play_and_learn(context["table"], context["rng"], context["epsilon"],
                          context["stats"])
    context["games"] += 1
    context["recent"].append(game["winner"])
    return game


def step(context: dict) -> dict:
    """走一局并把结果一起返回（含终局棋盘、最后一手、手数）。"""
    game = _play_one(context)
    data = snapshot(context)
    data["board"] = list(game["board"])
    data["winner"] = game["winner"]
    data["moves"] = len(game["trajectory"])
    # 落点顺序：前端用它一子一子地回放
    data["sequence"] = [int(key.split("|")[1]) for key, _ in game["trajectory"]]
    data["last"] = data["sequence"][-1] if data["sequence"] else None
    return data


def train_many(context: dict, games: int = 100) -> dict:
    """连跑若干局，只为更新 Q 表；返回状态，不返回棋盘。"""
    games = max(0, min(int(games), 5000))
    for _ in range(games):
        _play_one(context)
    return snapshot(context)


def reset(context: dict, epsilon: float | None = None) -> dict:
    """清空 Q 表与统计（随机数不清，避免每次重置后完全一样）。"""
    context["table"] = QTable()
    context["games"] = 0
    context["stats"] = ExploreStats()
    context["recent"].clear()
    if epsilon is not None:
        context["epsilon"] = max(0.0, min(1.0, float(epsilon)))
    return snapshot(context)


def set_epsilon(context: dict, epsilon: float) -> dict:
    context["epsilon"] = max(0.0, min(1.0, float(epsilon)))
    return snapshot(context)
