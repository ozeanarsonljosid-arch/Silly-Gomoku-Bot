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

from gomoku_v2.features import WINDOW, move_features

# 特征口径的名字，写进 JSON，防止将来换了定义却读到旧权重
FEATURE_NAME = "window5-v1"
FORMAT_VERSION = 1

# 初始权重：直接用 v1 手调的那组（0/1/10/200/20000/1000000）
DEFAULT_WEIGHTS = (0.0, 1.0, 10.0, 200.0, 20000.0, 1000000.0)


class LinearModel:
    """6 个权重 + 打分函数。权重是唯一的参数。"""

    def __init__(self, weights: Sequence[float] | None = None) -> None:
        """weights 长度必须是 6；不传就用 v1 的手调值。"""
        values = tuple(float(w) for w in (DEFAULT_WEIGHTS if weights is None else weights))
        if len(values) != WINDOW + 1:
            raise ValueError(f"weights 长度必须是 {WINDOW + 1}，收到 {len(values)}")
        self._weights = values

    @property
    def weights(self) -> tuple[float, ...]:
        """当前权重（长度 6 的 tuple，只读）。"""
        return self._weights

    def score(self, board, move, player) -> float:
        """给一步棋打分：w · move_features(board, move, player)。"""
        features = move_features(board, move, player)
        return sum(weight * value for weight, value in zip(self._weights, features))

    def best_move(self, board, player, moves) -> tuple[int, int]:
        """在候选 moves 里选分数最高的那个（同分取第一个）。"""
        if not moves:
            raise ValueError("moves 不能为空")

        best_move = None
        best_score = None
        for move in moves:
            value = self.score(board, move, player)
            if best_score is None or value > best_score:
                best_move, best_score = move, value
        return tuple(best_move)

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
