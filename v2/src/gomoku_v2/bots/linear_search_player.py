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

import json
from pathlib import Path

from gomoku_v2.bots.player import Player
from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.result import board_full, is_over, makes_five, winner
from gomoku_v2.core.rules import play
from gomoku_v2.features import BLACK, PATTERNS, WHITE, move_features_fast, window_counts

WIN_SCORE = 1_000_000.0
NORMALIZER = 572.0
SEARCH_RADIUS = 2


class LinearSearchPlayer(Player):
    """叶子评估 = w·f，搜索 = negamax + α-β。"""

    name = "linear-search"

    def __init__(self, weights=None, depth: int = 2, top_k: int = 8,
                 guard: bool = True, name: str = "linear-search",
                 max_depth: int = 5, time_limit_ms: int | None = None,
                 use_tt: bool = False, quiescence: bool = False) -> None:
        """构造。

        参数（新增的四个是 S22.3 的搜索增强，默认关闭以保持旧行为）：
            max_depth      迭代加深上限（time_limit_ms 给定时生效）
            time_limit_ms  每步时间预算；None = 固定 depth（旧行为）
            use_tt         是否启用置换表（需要 Zobrist）
            quiescence     是否启用威胁延伸（叶子处多看一眼成五/必堵）
        """
        if depth < 1:
            raise ValueError(f"depth 必须 ≥ 1，收到 {depth}")
        if top_k < 1:
            raise ValueError(f"top_k 必须 ≥ 1，收到 {top_k}")

        values = self._load_weights(weights)
        if len(values) != PATTERNS:
            raise ValueError(f"权重长度必须是 {PATTERNS}，收到 {len(values)}")

        self.weights = tuple(float(w) for w in values)
        self.depth = depth
        self.top_k = top_k
        self.guard = guard
        self.name = name
        self.max_depth = max_depth
        self.time_limit_ms = time_limit_ms
        self.use_tt = use_tt
        self.quiescence = quiescence

    @staticmethod
    def _load_weights(weights):
        """接受 32 个数的序列，或 weights.json 的路径。"""
        if weights is None:
            raise ValueError("必须提供 weights（序列或 weights.json 路径）")
        if isinstance(weights, (str, Path)):
            data = json.loads(Path(weights).read_text(encoding="utf-8"))
            return data["weights"]
        return list(weights)

    # ------------------------------------------------------------------
    #  公开接口
    # ------------------------------------------------------------------

    def choose(self, position) -> tuple[int, int]:
        """给出落点：护栏 → 搜索 → 返回最好的一步。"""
        moves = candidates(position.board, 3)      # 对局用半径 3
        if not moves:
            raise ValueError("没有可落子的点")

        if self.guard:
            forced = self._guard_move(position, moves)
            if forced is not None:
                return forced

        scores = self.score_moves(position.board, position.turn, moves)

        if self.depth == 1:
            # 深度 1：与贪心完全一致（排序取最高分，同分取第一个）
            best_index = max(range(len(moves)), key=lambda i: scores[i])
            return tuple(moves[best_index])

        ordered = self._ordered_moves(position, moves, self.top_k)
        best_move = ordered[0]
        best_value = -float("inf")
        alpha = -float("inf")

        for move in ordered:
            child = play(position, move)
            value = -self.negamax(child, self.depth - 1, -float("inf"), -alpha)
            if value > best_value:
                best_value = value
                best_move = move
            if best_value > alpha:
                alpha = best_value

        return tuple(best_move)

    # ------------------------------------------------------------------
    #  内部：评分与搜索
    # ------------------------------------------------------------------

    def score_moves(self, board, player, moves) -> list[float]:
        """一次算完一批候选的 Q 值（与 rl 的 LinearModel.scores 同公式）。"""
        base = window_counts(board, player)
        result = []
        for move in moves:
            features = move_features_fast(board, move, player, base)
            result.append(sum(w * f for w, f in zip(self.weights, features)) / NORMALIZER)
        return result

    def leaf_value(self, position) -> float:
        """叶子估值 = 我方最好一步的 Q − 对方最好一步的 Q。

        为什么减对方：我们的 32 个特征只数"自己的棋子"，
        单看自己的进攻潜力，看不出对方已经三连/四连。
        对同一个评估函数换边再算一次，就有了防守项。
        """
        moves = candidates(position.board, SEARCH_RADIUS)
        if not moves:
            return 0.0
        mine = max(self.score_moves(position.board, position.turn, moves))
        opponent = WHITE if position.turn == BLACK else BLACK
        theirs = max(self.score_moves(position.board, opponent, moves))
        return mine - theirs

    def negamax(self, position, depth: int, alpha: float, beta: float) -> float:
        """negamax + α-β，返回"当前该走一方"视角的分数。"""
        if is_over(position):
            if board_full(position) and winner(position) is None:
                return 0.0
            return -WIN_SCORE          # 上一手成五：轮到的一方已经输了

        if depth == 0:
            return self.leaf_value(position)

        moves = candidates(position.board, SEARCH_RADIUS)
        if not moves:
            return 0.0

        ordered = self._ordered_moves(position, moves, self.top_k)

        best = -float("inf")
        for move in ordered:
            child = play(position, move)
            value = -self.negamax(child, depth - 1, -beta, -alpha)
            if value > best:
                best = value
            if best > alpha:
                alpha = best
            if alpha >= beta:
                break               # α-β 剪枝
        return best

    def _ordered_moves(self, position, moves, limit: int):
        """按"我方进攻分 与 对方威胁分 的较大者"排序，取前 limit 个。

        只用我方进攻分排序会把"堵对方"的候选排除在外：
        堵点的我方进攻分通常很低，但它可能是唯一正确的选择。
        """
        mine = self.score_moves(position.board, position.turn, moves)
        opponent = WHITE if position.turn == BLACK else BLACK
        theirs = self.score_moves(position.board, opponent, moves)
        ranked = sorted(zip(moves, mine, theirs), key=lambda item: -max(item[1], item[2]))
        return [move for move, _, _ in ranked[:limit]]

    def _guard_move(self, position, moves):
        """护栏：先看能不能直接成五，再看要不要堵。"""
        board = position.board
        player = position.turn
        for move in moves:
            if makes_five(board, move, player):
                return tuple(move)

        opponent = WHITE if player == BLACK else BLACK
        for move in moves:
            if makes_five(board, move, opponent):
                return tuple(move)
        return None
