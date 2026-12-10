"""线性评估 + α-β 搜索的棋手（"v1 改版"）。

为什么要有它（decisions D28 之后）：
    纯线性模型是"深度 1"：给每一步打分，挑最高分。
    v1 是"评估 + negamax + α-β（4~5 层）"。
    只练评估、不加搜索，棋力上不去——S22.1 的三次实验都印证了这点。

为什么写在 bots/ 而不是 rl/：
    它是产品侧的"玩家"，要能被 arena / server / match 直接使用。
    按 contracts（D16/D13），产品不 import rl，所以权重从 JSON 读，公式自己实现：
        Q = (w · f) / 572      （与 rl/linear/model.py 完全一致）

搜索的两种模式：
    · 固定深度（time_limit_ms=None）：可复现，用于对比算法。
    · 迭代加深 + 时间预算：从深度 1 逐层加深，超时就用上一层的结果；
      和 v1 的"1 秒预算"公平对比时用这个。

三种加速（S22.3）：
    Zobrist 哈希 → 置换表（同一局面不重复算）
    置换表里的 best move → 提前试好棋，剪枝更狠
    威胁延伸（quiescence）→ 叶子处再看一眼"成五/必堵"，治地平线效应
"""

import json
import math
import random
import time
from pathlib import Path

from gomoku_v2.bots import zobrist
from gomoku_v2.bots.player import Player
from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.result import board_full, is_over, makes_five, winner
from gomoku_v2.core.rules import play
from gomoku_v2.features import (BLACK, FEATURE_SIZE, WHITE, move_features_fast,
                                window_features)

WIN_SCORE = 1_000_000.0

# 产品侧默认权重（v2 双视角，= v1 的对称评估）
DEFAULT_WEIGHTS_PATH = Path(__file__).resolve().parent / "weights" / "linear-v2-default.json"
NORMALIZER = 572.0
SEARCH_RADIUS = 2
MAX_EXTENSION = 2          # 威胁延伸最多再加几层

EXACT, LOWER, UPPER = 0, 1, 2


class _SearchTimeout(Exception):
    """时间预算用完，用异常从递归里跳出来。"""


class LinearSearchPlayer(Player):
    """叶子评估 = w·f，搜索 = negamax + α-β。"""

    name = "linear-search"

    def __init__(self, weights=None, depth: int = 2, top_k: int = 8,
                 guard: bool = True, name: str = "linear-search",
                 max_depth: int = 5, time_limit_ms: int | None = None,
                 use_tt: bool = False, quiescence: bool = False,
                 leaf_mode: str = "best", search_radius: int = SEARCH_RADIUS,
                 selection: str = "greedy",
                 delta_start: float = 0.15, delta_min: float = 0.04,
                 delta_decay: float = 0.85,
                 temperature_start: float = 0.10, temperature_min: float = 0.02,
                 temperature_decay: float = 0.90,
                 rng: random.Random | None = None) -> None:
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
        if selection not in ("greedy", "softmax"):
            raise ValueError(f"selection 必须是 greedy/softmax，收到 {selection}")

        values = self._load_weights(weights)
        if len(values) != FEATURE_SIZE:
            raise ValueError(f"权重长度必须是 {FEATURE_SIZE}，收到 {len(values)}")

        self.weights = tuple(float(w) for w in values)
        self.depth = depth
        self.top_k = top_k
        self.guard = guard
        self.name = name
        self.max_depth = max_depth
        self.time_limit_ms = time_limit_ms
        self.use_tt = use_tt
        self.quiescence = quiescence
        self.leaf_mode = leaf_mode     # "best"（旧）或 "static"（搜索更快）
        self.search_radius = search_radius
        self._tt = {}            # {hash: (depth, value, flag, best_move)}
        self._deadline = None
        self.nodes = 0           # 最近一次 choose 访问的节点数（调试用）
        self.depth_reached = 0   # 迭代加深实际完成到的深度（调试用）
        self.selection = selection
        self.delta_start = delta_start
        self.delta_min = delta_min
        self.delta_decay = delta_decay
        self.temperature_start = temperature_start
        self.temperature_min = temperature_min
        self.temperature_decay = temperature_decay
        self._rng = rng if rng is not None else random.Random()

    @staticmethod
    def _load_weights(weights):
        """接受 64 个数的序列（v2 双视角），或 weights.json 的路径。"""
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

        ply = self._our_ply(position)

        if self.time_limit_ms is None:
            return self._fixed_depth_choose(position, moves, ply)
        return self._budgeted_choose(position, moves, ply)

    # ------------------------------------------------------------------
    #  固定深度：保持旧行为，可复现
    # ------------------------------------------------------------------

    def _fixed_depth_choose(self, position, moves, ply: int):
        scores = self.score_moves(position.board, position.turn, moves)

        if self.depth == 1:
            # 深度 1：与贪心完全一致（排序取最高分，同分取第一个）
            best_index = max(range(len(moves)), key=lambda i: scores[i])
            return tuple(moves[best_index])

        ordered = self._ordered_moves(position, moves, self.top_k, include_defence=True)
        best_move = ordered[0]
        best_value = -float("inf")
        alpha = -float("inf")
        values = []

        for move in ordered:
            child = play(position, move)
            value = -self.negamax(child, self.depth - 1, -float("inf"), -alpha)
            values.append((move, value))
            if value > best_value:
                best_value = value
                best_move = move
            if best_value > alpha:
                alpha = best_value

        return self._maybe_sample(values, ply)

    # ------------------------------------------------------------------
    #  迭代加深 + 时间预算（与 v1 公平对比时用）
    # ------------------------------------------------------------------

    def _budgeted_choose(self, position, moves, ply: int):
        self.nodes = 0
        self._tt.clear()
        self._deadline = time.perf_counter() + self.time_limit_ms / 1000.0

        root_hash = zobrist.board_hash(position.board, position.turn)
        ordered = self._ordered_moves(position, moves, self.top_k, include_defence=True)
        values = [(move, -float("inf")) for move in ordered]
        best_value = -float("inf")

        for depth in range(1, self.max_depth + 1):
            try:
                move, best_value, values = self._root(position, root_hash, ordered, depth)
            except _SearchTimeout:
                break
            self.depth_reached = depth
            if abs(best_value) >= WIN_SCORE / 2:
                break               # 已经看到必胜/必败，不用再深
        return self._maybe_sample(values, ply)

    def _root(self, position, root_hash, ordered, depth):
        alpha = -float("inf")
        beta = float("inf")
        best_move = ordered[0]
        best_value = -float("inf")
        values = []

        for move in ordered:
            child_hash = zobrist.switch_turn(
                zobrist.toggle(root_hash, move[0], move[1], position.turn))
            child = play(position, move)
            value = -self._search(child, child_hash, depth - 1, -beta, -alpha, 0)
            values.append((move, value))
            if value > best_value:
                best_value = value
                best_move = move
            if best_value > alpha:
                alpha = best_value
            if alpha >= beta:
                break
        return best_move, best_value, values

    # ------------------------------------------------------------------
    #  内部：评分与搜索
    # ------------------------------------------------------------------

    def score_moves(self, board, player, moves) -> list[float]:
        """一次算完一批候选的 Q 值（64 维双视角，与 rl 的 LinearModel.scores 同公式）。"""
        base = window_features(board, player)
        result = []
        for move in moves:
            features = move_features_fast(board, move, player, base)
            result.append(sum(w * f for w, f in zip(self.weights, features)) / NORMALIZER)
        return result

    def static_value(self, position) -> float:
        """静态局面分：一次 64 维特征 + 点积（不枚举候选）。"""
        features = window_features(position.board, position.turn)
        return sum(w * f for w, f in zip(self.weights, features)) / NORMALIZER

    def leaf_value(self, position) -> float:
        """叶子估值 = 我方最好一步的 Q。

        v2 的 Q 已经包含对方视角（64 维特征），
        所以不用再手工减"对方最好一步"。
        """
        moves = candidates(position.board, self.search_radius)
        if not moves:
            return 0.0
        return max(self.score_moves(position.board, position.turn, moves))

    def negamax(self, position, depth: int, alpha: float, beta: float) -> float:
        """固定深度版 negamax（不启用时间预算；保持旧行为）。"""
        return self._search(position, None, depth, alpha, beta, 0)

    def _check_time(self):
        if self._deadline is not None and time.perf_counter() > self._deadline:
            raise _SearchTimeout()

    def _search(self, position, h, depth: int, alpha: float, beta: float,
                extension: int) -> float:
        """negamax + α-β + 可选置换表 + 可选威胁延伸。

        返回"当前该走一方"视角的分数。
        """
        self.nodes += 1
        self._check_time()

        if is_over(position):
            if board_full(position) and winner(position) is None:
                return 0.0
            return -WIN_SCORE          # 上一手成五：轮到的一方输了

        if depth == 0:
            return self._leaf(position, h, extension)

        tt_move = None
        if self.use_tt and h is not None:
            entry = self._tt.get(h)
            if entry is not None:
                entry_depth, entry_value, entry_flag, entry_move = entry
                tt_move = entry_move
                if entry_depth >= depth:
                    if entry_flag == EXACT:
                        return entry_value
                    if entry_flag == LOWER and entry_value >= beta:
                        return entry_value
                    if entry_flag == UPPER and entry_value <= alpha:
                        return entry_value

        moves = candidates(position.board, self.search_radius)
        if not moves:
            return 0.0

        ordered = self._ordered_moves(position, moves, self.top_k, include_defence=True)
        if tt_move is not None and tt_move in ordered:
            ordered.remove(tt_move)
            ordered.insert(0, tt_move)      # 置换表里的好棋先试

        alpha_orig = alpha
        best = -float("inf")
        best_move = ordered[0]

        for move in ordered:
            child_hash = None if h is None else zobrist.switch_turn(
                zobrist.toggle(h, move[0], move[1], position.turn))
            child = play(position, move)
            value = -self._search(child, child_hash, depth - 1, -beta, -alpha, extension)
            if value > best:
                best = value
                best_move = move
            if best > alpha:
                alpha = best
            if alpha >= beta:
                break               # α-β 剪枝

        if self.use_tt and h is not None:
            if best <= alpha_orig:
                flag = UPPER
            elif best >= beta:
                flag = LOWER
            else:
                flag = EXACT
            self._tt[h] = (depth, best, flag, best_move)

        return best

    def _leaf(self, position, h, extension: int) -> float:
        """叶子：静态分；启用威胁延伸时先处理"成五/必堵"。"""
        if not self.quiescence or extension >= MAX_EXTENSION:
            return self._static_or_best(position)

        moves = candidates(position.board, self.search_radius)
        if not moves:
            return 0.0

        player = position.turn
        opponent = WHITE if player == BLACK else BLACK

        for move in moves:
            if makes_five(position.board, move, player):
                return WIN_SCORE

        threats = [move for move in moves if makes_five(position.board, move, opponent)]
        if not threats:
            return self._static_or_best(position)

        # 必须堵：只试前几个堵点，再往下看一层（最多延伸 MAX_EXTENSION 层）
        ordered = self._ordered_moves(position, moves, 3)
        best = -float("inf")
        for move in ordered:
            child_hash = None if h is None else zobrist.switch_turn(
                zobrist.toggle(h, move[0], move[1], player))
            child = play(position, move)
            value = -self._search(child, child_hash, 0, -float("inf"),
                                  float("inf"), extension + 1)
            if value > best:
                best = value
        return best

    def _static_or_best(self, position) -> float:
        if self.leaf_mode == "static":
            return self.static_value(position)
        return self.leaf_value(position)

    def _our_ply(self, position) -> int:
        """我方已经下了几手（0 表示第一手）；用来给 δ/T 退火定位。"""
        count = 0
        for row in position.board:
            for cell in row:
                if cell == position.turn:
                    count += 1
        return count

    def _anneal(self, ply: int) -> tuple[float, float]:
        """返回当前手数的 (δ, T)：越往后越小，到下限为止。"""
        delta = max(self.delta_min, self.delta_start * self.delta_decay ** ply)
        temperature = max(
            self.temperature_min,
            self.temperature_start * self.temperature_decay ** ply,
        )
        return delta, temperature

    def _maybe_sample(self, values, ply: int):
        """greedy：取最高分；softmax：在 δ 邻域里按 exp(v/T) 抽一个。

        参数：
            values  [(落点, 根搜索分值), ...]
            ply     我方第几手（决定 δ/T）
        """
        if not values:
            raise ValueError("根候选为空")
        if self.selection == "greedy" or len(values) == 1:
            return tuple(max(values, key=lambda item: item[1])[0])

        best = max(value for _, value in values)
        if best >= WIN_SCORE / 2:
            kept = [(move, value) for move, value in values if value >= WIN_SCORE / 2]
        else:
            delta, _ = self._anneal(ply)
            kept = [(move, value) for move, value in values if value >= best - delta]

        _, temperature = self._anneal(ply)
        weights = [math.exp((value - best) / max(temperature, 1e-9)) for _, value in kept]
        total = sum(weights)
        if total <= 0:
            return tuple(max(values, key=lambda item: item[1])[0])

        threshold = self._rng.random() * total
        running = 0.0
        for (move, _), weight in zip(kept, weights):
            running += weight
            if running >= threshold:
                return tuple(move)
        return tuple(kept[-1][0])

    def _ordered_moves(self, position, moves, limit: int, include_defence: bool = False):
        """候选排序，取前 limit 个。

        include_defence=True（根节点用）：按 max(我方分, 对方分) 排，
        保证"堵对方"的候选不会被淘汰（S22.2d 的教训）。
        include_defence=False（内部节点用）：只按我方分排，省一半时间；
        但会把"我方一步成五"和"堵对方成五"的点手动提到最前，
        所以关键战术不会被漏掉。
        """
        mine = self.score_moves(position.board, position.turn, moves)

        if include_defence:
            opponent = WHITE if position.turn == BLACK else BLACK
            theirs = self.score_moves(position.board, opponent, moves)
            ranked = sorted(zip(moves, mine, theirs), key=lambda item: -max(item[1], item[2]))
            return [move for move, _, _ in ranked[:limit]]

        ranked = sorted(zip(moves, mine), key=lambda item: -item[1])
        ordered = [move for move, _ in ranked]

        opponent = WHITE if position.turn == BLACK else BLACK
        tactical = []
        for move in moves:
            if makes_five(position.board, move, position.turn):
                tactical.append(move)
            elif makes_five(position.board, move, opponent):
                tactical.append(move)      # 必须堵
        head = [move for move in tactical if move in ordered]
        rest = [move for move in ordered if move not in head]
        return (head + rest)[:limit]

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
