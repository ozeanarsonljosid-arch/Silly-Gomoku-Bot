"""线性估值：Q(s, a) = w · f(s, a)。

只负责三件事：
    1. 拿 6 个权重当参数
    2. 给"局面 + 落点"打分（Q 值）
    3. 把权重存成 JSON / 从 JSON 读回来

训练（怎么改这 6 个数）不在这里，在 train.py。
"""

from pathlib import Path
from typing import Sequence

# 特征口径的名字，写进 JSON，防止将来换了定义却读到旧权重
FEATURE_NAME = "window5-v1"
FORMAT_VERSION = 1

# 初始权重：直接用 v1 手调的那组（0/1/10/200/20000/1000000）
DEFAULT_WEIGHTS = (0.0, 1.0, 10.0, 200.0, 20000.0, 1000000.0)


class LinearModel:
    """6 个权重 + 打分函数。权重是唯一的参数。"""

    def __init__(self, weights: Sequence[float] | None = None) -> None:
        """weights 长度必须是 6；不传就用 v1 的手调值。

        参数：
            weights  6 个数，对应 f0..f5 的权重

        异常：
            ValueError  长度不是 6
        """
        raise NotImplementedError("S20.2b 实现")

    @property
    def weights(self) -> tuple[float, ...]:
        """当前权重（长度 6 的 tuple，只读）。"""
        raise NotImplementedError("S20.2b 实现")

    def score(self, board, move, player) -> float:
        """给一步棋打分：w · move_features(board, move, player)。

        参数：
            board   落子前的 15×15 棋盘
            move    (row, col)
            player  1 或 2

        返回：
            一个浮点数；越大表示这一步越值得走。
        """
        raise NotImplementedError("S20.2b 实现")

    def best_move(self, board, player, moves) -> tuple[int, int]:
        """在候选 moves 里选分数最高的那个（同分取第一个）。

        参数：
            board   15×15 棋盘
            player  1 或 2
            moves   候选落点列表 [(row, col), ...]，不能为空

        返回：
            (row, col)

        异常：
            ValueError  moves 为空
        """
        raise NotImplementedError("S20.2b 实现")

    def as_dict(self, meta: dict | None = None) -> dict:
        """导出成可以 json.dump 的字典。

        结构：
            {"format": 1,
             "feature": "window5-v1",
             "weights": [6 个数],
             "meta": {...}}        ← meta 可选，训练信息放这里
        """
        raise NotImplementedError("S20.2b 实现")

    def save(self, path: str | Path, meta: dict | None = None) -> None:
        """把 as_dict() 写成 JSON 文件（UTF-8，缩进 2）。"""
        raise NotImplementedError("S20.2b 实现")

    @classmethod
    def load(cls, path: str | Path) -> "LinearModel":
        """从 JSON 读回权重。

        只读 format / feature / weights 三个字段；
        meta 不参与构造（需要的话调用方自己读文件）。

        异常：
            ValueError  format 不认识，或 feature 不是 "window5-v1"
        """
        raise NotImplementedError("S20.2b 实现")
