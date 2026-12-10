"""线性评估 + α-β 搜索的棋手（"v1 改版"）。

为什么要有它（decisions D28 之后）：
    纯线性模型是"深度 1"：给每一步打分，挑最高分。
    v1 是"评估 + negamax + α-β（5 层）"。
    只练评估、不加搜索，棋力上不去——S22.1 的三次实验都印证了这点。
    这个类把"学到的评估"放进搜索里，才谈得上和 v1 比。

为什么写在 bots/ 而不是 rl/：
    它是产品侧的"玩家"，要能被 arena / server / match 直接使用。
    按 contracts（D16/D13），产品不 import rl，所以权重从 JSON 读，公式自己实现：
        Q = (w · f) / 572      （与 rl/linear/model.py 完全一致）

搜索设计：
    · 候选：core.candidates(board, radius=2)（搜索里比落子用的 3 格更窄，控分支）
    · 排序：按静态 Q 排序，每层只取前 top_k 个
    · 叶子：depth=0 时返回"该方最好一步的 Q"（与训练样本口径一致）
    · 终局：直接给 ±WIN_SCORE
    · 护栏：一步成五 / 必须堵，先于搜索
"""

from pathlib import Path

from gomoku_v2.bots.player import Player

WIN_SCORE = 1_000_000.0


class LinearSearchPlayer(Player):
    """叶子评估 = w·f，搜索 = negamax + α-β。"""

    name = "linear-search"

    def __init__(self, weights=None, depth: int = 2, top_k: int = 8,
                 guard: bool = True, name: str = "linear-search") -> None:
        """构造。

        参数：
            weights  32 个权重（序列），或 weights.json 的路径（str/Path）
            depth    搜索深度：1 = 与贪心等价，2 = 多看对手一手
            top_k    每层保留的候选数（控制分支因子）
            guard    是否启用"一步成五 / 必须堵"护栏
            name     显示名（arena 的记录里用）

        异常：
            ValueError  权重长度不是 32，或 depth < 1，或 top_k < 1
        """
        raise NotImplementedError("S22.2b 实现")

    # ------------------------------------------------------------------
    #  公开接口
    # ------------------------------------------------------------------

    def choose(self, position) -> tuple[int, int]:
        """给出落点：护栏 → 搜索 → 返回最好的一步。

        参数：
            position  Position（只读）

        返回：
            (row, col)
        """
        raise NotImplementedError("S22.2b 实现")

    # ------------------------------------------------------------------
    #  内部：评分与搜索（仅供测试与调试）
    # ------------------------------------------------------------------

    def score_moves(self, board, player, moves) -> list[float]:
        """一次算完一批候选的 Q 值（与 rl 的 LinearModel.scores 同公式）。"""
        raise NotImplementedError("S22.2b 实现")

    def leaf_value(self, position) -> float:
        """叶子估值：从"该方最好一步"的 Q 看当前局面对该方多好。"""
        raise NotImplementedError("S22.2b 实现")

    def negamax(self, position, depth: int, alpha: float, beta: float) -> float:
        """negamax + α-β。

        返回：
            从"当前该走的一方"视角的分数。
        """
        raise NotImplementedError("S22.2b 实现")
