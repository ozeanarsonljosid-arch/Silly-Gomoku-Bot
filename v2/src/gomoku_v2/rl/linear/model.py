"""线性估值：Q(s, a) = w · f(s, a)。

只负责三件事：
    1. 拿 6 个权重当参数
    2. 给"局面 + 落点"打分（Q 值）
    3. 把权重存成 JSON / 从 JSON 读回来

训练（怎么改这 6 个数）不在这里，在 train.py。
"""

import json
from pathlib import Path
from typing import Sequence

from gomoku_v2.features import FEATURE_NAME, FEATURE_SIZE, PATTERNS, WINDOW_TOTAL, move_features

# 特征口径的名字，写进 JSON，防止将来换了定义却读到旧权重
FORMAT_VERSION = 2          # v2：64 维双视角特征

# v1 手调权重（按"窗口里有几颗子"给分）
V1_WEIGHTS = (0.0, 1.0, 10.0, 200.0, 20000.0, 1000000.0)

# 我方 32 类：沿用 v1 的"按子数给分"（除以 1000 缩放）
_OWN_WEIGHTS = tuple(
    V1_WEIGHTS[bin(mask).count("1")] / 1000.0 for mask in range(PATTERNS)
)

# 对方 32 类：同一套值的相反数
# → 初值 = v1 的对称评估 score_for(me) − score_for(opp)
DEFAULT_WEIGHTS = _OWN_WEIGHTS + tuple(-w for w in _OWN_WEIGHTS)

# 打分时 f 先除以窗口总数，即公式 (7) 的 g = f / 572
NORMALIZER = float(WINDOW_TOTAL)


class LinearModel:
    """6 个权重 + 打分函数。权重是唯一的参数。"""

    def __init__(self, weights: Sequence[float] | None = None) -> None:
        """weights 长度必须是 6；不传就用 v1 的手调值。"""
        self.set_weights(DEFAULT_WEIGHTS if weights is None else weights)

    @property
    def weights(self) -> tuple[float, ...]:
        """当前权重（长度 6 的 tuple，只读）。"""
        return self._weights

    def set_weights(self, weights: Sequence[float]) -> None:
        """替换全部 64 个权重（双视角；训练时用）。"""
        values = tuple(float(w) for w in weights)
        if len(values) != FEATURE_SIZE:
            raise ValueError(f"weights 长度必须是 {FEATURE_SIZE}，收到 {len(values)}")
        self._weights = values

    def score(self, board, move, player) -> float:
        """给一步棋打分：g = f/572，再算 w · g。"""
        features = move_features(board, move, player)
        return sum(weight * value for weight, value in zip(self._weights, features)) / NORMALIZER

    def scores(self, board, player, moves) -> list[float]:
        """一次算完一批候选的 Q 值（有 C++ 内核就用它，否则纯 Python）。"""
        from gomoku_v2.rl.linear.kernel import score_candidates

        return score_candidates(board, player, moves, self._weights)

    def best_move(self, board, player, moves) -> tuple[int, int]:
        """在候选 moves 里选分数最高的那个（同分取第一个）。"""
        if not moves:
            raise ValueError("moves 不能为空")

        values = self.scores(board, player, moves)
        best_index = 0
        for index in range(1, len(values)):
            if values[index] > values[best_index]:
                best_index = index
        return tuple(moves[best_index])

    def as_dict(self, meta: dict | None = None) -> dict:
        """导出成可以 json.dump 的字典（含 format / feature / weights）。"""
        data = {
            "format": FORMAT_VERSION,
            "feature": FEATURE_NAME,
            "weights": list(self._weights),
        }
        if meta is not None:
            data["meta"] = meta
        return data

    def save(self, path: str | Path, meta: dict | None = None) -> None:
        """把 as_dict() 写成 JSON 文件（UTF-8，缩进 2）。"""
        Path(path).write_text(
            json.dumps(self.as_dict(meta), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> "LinearModel":
        """从 JSON 读回权重；format 或 feature 不认识就抛 ValueError。"""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("format") != FORMAT_VERSION:
            raise ValueError(f"weights 格式版本不支持：{data.get('format')}")
        if data.get("feature") != FEATURE_NAME:
            raise ValueError(f"特征口径不匹配：{data.get('feature')} != {FEATURE_NAME}")
        return cls(data["weights"])
