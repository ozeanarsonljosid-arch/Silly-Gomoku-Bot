"""运行时设置：网页/服务器会读这里。想手动改权重或搜索预算，改这个文件。

这个文件只放“运行时参数”：
  · 监听地址/端口；
  · 每步 MCTS 模拟次数；
  · 是否启用战术护栏；
  · 手动指定权重文件（留 None 就自动找最新）。

不放：
  · 网络结构（channels/kernel）——在 net/model.py；
  · 训练超参数（epoch/lr）——在 train/iterative.py；
  · 数据生成逻辑——在 selfplay.py。

改完重启服务器（launch.cmd）才会生效。
"""

from __future__ import annotations

import os
from pathlib import Path

# v4/ 根目录：src/ozean_v4/settings.py → 上溯 2 层
V4_ROOT = Path(__file__).resolve().parents[2]

# ── 服务器 ────────────────────────────────────────────────
HOST = os.environ.get("OZEAN_HOST", "127.0.0.1")
PORT = 8000

# ── 搜索 ──────────────────────────────────────────────────
# 每步 MCTS 模拟次数；越大越强、越慢。
SIMULATIONS = 600

# 是否启用“立刻成五 / 必须堵五”的护栏。
USE_GUARD = True

# VCF：连续冲四战术求解；在 MCTS 之前运行。
USE_VCF = True
USE_VCT = False
VCF_TIME_MS = 200
VCF_DEPTH = 8

# 模型包注册表与每个包独立的人机棋谱目录。
PACKAGES_DIR = V4_ROOT / "packages"
HUMANPLAY_DIR = V4_ROOT / "humanplay"

# 人机对局：内存里保留 moves，结束后写 JSON 到 humanplay/<package_id>/。
SAVE_HUMAN_GAMES = True
HUMAN_GAMES_DIR = HUMANPLAY_DIR

# ── 网页随机性 ────────────────────────────────────────────
# 只在前几手给 MCTS 根节点加一点 Dirichlet 噪声，
# 让每局开局不完全一样；中后盘不加，避免主动下坏棋。
WEB_NOISE = True
WEB_NOISE_EPSILON = 0.3     # 只给前两步加 0.3 噪声
WEB_NOISE_PLIES = 2         # 只给前两步加噪声

# 关闭中心随机开局；只靠前两步的根噪声产生变化。
WEB_RANDOM_OPENING = False
WEB_OPENING_RADIUS = 2      # 以天元为中心，半径 2 的 5×5 区域

# 前两步从 MCTS 访问分布的前 K 名里随机选，保证开局有变化。
WEB_OPENING_SAMPLE = True
WEB_OPENING_SAMPLE_PLIES = 2
WEB_OPENING_TOP_K = 3

# ── 权重 ──────────────────────────────────────────────────
# 手动指定：填绝对路径，例如：
# WEIGHTS_PATH = r"D:\...\v4\runs\iterative\b-smoke\weights.pt"
# 留 None：自动找 runs/experiments 和 runs/iterative 里最新的 weights.pt。
# 100 局 C 结果退化，先固定回 s800；要试 C 可临时改这里或 OZEAN_WEIGHTS。
WEIGHTS_PATH: str | None = r"runs\katago_rl\large-kl02-s800\weights.pt"


def latest_weights() -> Path | None:
    """在 runs/experiments 和 runs/iterative 里找最新的 weights.pt。"""
    candidates = (
        list((V4_ROOT / "runs" / "experiments").glob("*/weights.pt"))
        + list((V4_ROOT / "runs" / "iterative").glob("*/weights.pt"))
        + list((V4_ROOT / "runs" / "katago_rl").glob("*/weights.pt"))
        + list((V4_ROOT / "runs" / "katago").glob("*/weights.pt"))
    )
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def resolve_weights() -> Path | None:
    """决定网页加载哪份权重。

    优先级：
      ① 环境变量 OZEAN_WEIGHTS（不改代码的临时覆盖）；
      ② 本文件的 WEIGHTS_PATH；
      ③ 自动找最新。
    """
    env_value = os.environ.get("OZEAN_WEIGHTS")
    if env_value:
        return Path(env_value)

    if WEIGHTS_PATH:
        return Path(WEIGHTS_PATH)

    return latest_weights()
