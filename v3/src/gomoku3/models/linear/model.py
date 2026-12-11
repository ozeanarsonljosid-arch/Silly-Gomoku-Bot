"""models/linear/model.py —— 线性模型本体。

唯一职责：64 个权重怎么打分、怎么存取。
实现 models.base.Model 的 evaluate()。
"""

import json
from pathlib import Path
from typing import Sequence

from gomoku3.models.linear import features
from gomoku3.models.linear.features import FEATURE_NAME, FEATURE_SIZE, PATTERNS, WINDOW_TOTAL
from gomoku3.models.linear.kernel import score_candidates

# 权重文件格式（只此一种；读到别的就报错）
FORMAT_VERSION = 1

# v1 手调权重（按"窗口里有几颗子"给分）
V1_WEIGHTS = (0.0, 1.0, 10.0, 200.0, 20000.0, 1000000.0)

_OWN_WEIGHTS = tuple(V1_WEIGHTS[bin(mask).count("1")] / 1000.0 for mask in range(PATTERNS))
DEFAULT_WEIGHTS = _OWN_WEIGHTS + tuple(-w for w in _OWN_WEIGHTS)

NORMALIZER = float(WINDOW_TOTAL)


class LinearModel:
    """64 个权重 + 打分函数。"""

    name = "linear"

    def __init__(self, weights: Sequence[float] | None = None) -> None:
        self.set_weights(DEFAULT_WEIGHTS if weights is None else weights)

    @property
    def weights(self) -> tuple[float, ...]:
        return self._weights

    def set_weights(self, weights: Sequence[float]) -> None:
        values = tuple(float(w) for w in weights)
        if len(values) != FEATURE_SIZE:
            raise ValueError(f"weights 长度必须是 {FEATURE_SIZE}，收到 {len(values)}")
        self._weights = values

    def evaluate(self, board, player: int, moves) -> list[float]:
        """返回每个候选的 Q 值（有 C++ 内核就用它，否则纯 Python）。"""
        return score_candidates(board, player, moves, self._weights)

    def board_value(self, board, player: int) -> float:
        """整盘静态分：一次 64 维特征 + 点积（叶子快速路径）。"""
        feats = features.window_features(board, player)
        return sum(w * f for w, f in zip(self._weights, feats)) / NORMALIZER

    def score(self, board, move, player) -> float:
        """单步打分：g = f/572，再算 w · g。"""
        feats = features.move_features(board, move, player)
        return sum(w * f for w, f in zip(self._weights, feats)) / NORMALIZER

    def best_move(self, board, player, moves):
        """候选里分数最高的一步（同分取第一个）。"""
        if not moves:
            raise ValueError("moves 不能为空")
        values = self.evaluate(board, player, moves)
        best = 0
        for index in range(1, len(values)):
            if values[index] > values[best]:
                best = index
        return tuple(moves[best])

    def as_dict(self, meta: dict | None = None) -> dict:
        data = {
            "format": FORMAT_VERSION,
            "feature": FEATURE_NAME,
            "weights": list(self._weights),
        }
        if meta is not None:
            data["meta"] = meta
        return data

    def save(self, path, meta: dict | None = None) -> None:
        Path(path).write_text(
            json.dumps(self.as_dict(meta), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path) -> "LinearModel":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("format") != FORMAT_VERSION:
            raise ValueError(f"weights 格式版本不支持：{data.get('format')}")
        if data.get("feature") != FEATURE_NAME:
            raise ValueError(f"特征口径不匹配：{data.get('feature')} != {FEATURE_NAME}")
        return cls(data["weights"])
