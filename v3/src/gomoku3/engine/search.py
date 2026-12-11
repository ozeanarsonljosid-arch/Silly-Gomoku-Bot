"""engine/search.py —— 搜索。

唯一职责：用任意 Model 的分数做 negamax + αβ + 置换表 + 迭代加深。
不 import 具体模型（只接收 Model 协议）。
"""

import time

from gomoku3.engine import zobrist
from gomoku3.env.board import board_full, is_over, makes_five, play, winner
from gomoku3.env.candidates import candidates

WIN_SCORE = 1_000_000.0
MAX_EXTENSION = 2
EXACT, LOWER, UPPER = 0, 1, 2


class _Timeout(Exception):
    """时间预算用完。"""


def search(position, model, moves, *, budget_ms: int = 1000, max_depth: int = 5,
           top_k: int = 8, radius: int = 2, use_tt: bool = True):
    """返回 (最好的一步, 分值, [(候选, 分值), ...], 实际完成深度)。"""
    engine = _Searcher(position, model, top_k, radius, use_tt, budget_ms)
    return engine.run(moves, max_depth)


class _Searcher:
    def __init__(self, position, model, top_k, radius, use_tt, budget_ms):
        self.position = position
        self.model = model
        self.top_k = top_k
        self.radius = radius
        self.use_tt = use_tt
        self.deadline = time.perf_counter() + budget_ms / 1000.0
        self.tt = {}
        self.nodes = 0
        self.depth_reached = 0

    def run(self, moves, max_depth):
        ordered = self._order(self.position, moves)
        best_move, best_value = ordered[0], -float("inf")
        values = []
        for depth in range(1, max_depth + 1):
            try:
                move, value, values = self._root(ordered, depth)
            except _Timeout:
                break
            best_move, best_value = move, value
            self.depth_reached = depth
            if abs(value) >= WIN_SCORE / 2:
                break
        return tuple(best_move), best_value, values, self.depth_reached

    def _root(self, ordered, depth):
        alpha, beta = -float("inf"), float("inf")
        best_move, best_value = ordered[0], -float("inf")
        values = []
        hash_ = zobrist.board_hash(self.position.board, self.position.turn)
        for move in ordered:
            child = play(self.position, move)
            child_hash = zobrist.switch_turn(
                zobrist.toggle(hash_, move[0], move[1], self.position.turn))
            value = -self._search(child, child_hash, depth - 1, -beta, -alpha, 0)
            values.append((move, value))
            if value > best_value:
                best_value, best_move = value, move
            alpha = max(alpha, value)
        return best_move, best_value, values

    def _search(self, position, hash_, depth, alpha, beta, extension):
        self.nodes += 1
        if time.perf_counter() > self.deadline:
            raise _Timeout()

        if is_over(position):
            if board_full(position) and winner(position) is None:
                return 0.0
            return -WIN_SCORE

        if depth == 0:
            return self._leaf(position, extension)

        tt_move = None
        if self.use_tt:
            entry = self.tt.get(hash_)
            if entry is not None:
                entry_depth, entry_value, entry_flag, tt_move = entry
                if entry_depth >= depth:
                    if entry_flag == EXACT:
                        return entry_value
                    if entry_flag == LOWER and entry_value >= beta:
                        return entry_value
                    if entry_flag == UPPER and entry_value <= alpha:
                        return entry_value

        moves = candidates(position.board, self.radius)
        if not moves:
            return 0.0

        ordered = self._order(position, moves)
        if tt_move is not None and tt_move in ordered:
            ordered.remove(tt_move)
            ordered.insert(0, tt_move)

        alpha_orig = alpha
        best = -float("inf")
        best_move = ordered[0]
        for move in ordered:
            child = play(position, move)
            child_hash = zobrist.switch_turn(
                zobrist.toggle(hash_, move[0], move[1], position.turn))
            value = -self._search(child, child_hash, depth - 1, -beta, -alpha, extension)
            if value > best:
                best, best_move = value, move
            alpha = max(alpha, best)
            if alpha >= beta:
                break

        if self.use_tt:
            if best <= alpha_orig:
                flag = UPPER
            elif best >= beta:
                flag = LOWER
            else:
                flag = EXACT
            self.tt[hash_] = (depth, best, flag, best_move)
        return best

    def _leaf(self, position, extension):
        board = position.board
        moves = candidates(board, self.radius)
        if not moves:
            return 0.0

        player = position.turn
        opponent = 2 if player == 1 else 1
        for move in moves:
            if makes_five(board, move, player):
                return WIN_SCORE

        threats = [move for move in moves if makes_five(board, move, opponent)]
        if not threats:
            return self._static(position, moves)
        if len(threats) >= 2:
            return -WIN_SCORE
        if extension >= MAX_EXTENSION:
            return self._static(position, moves)
        child = play(position, threats[0])
        return -self._leaf(child, extension + 1)

    def _static(self, position, moves):
        """模型若提供 board_value 就用它（快），否则退回枚举候选。"""
        board_value = getattr(self.model, "board_value", None)
        if board_value is not None:
            return board_value(position.board, position.turn)
        return max(self.model.evaluate(position.board, position.turn, moves))

    def _order(self, position, moves):
        board = position.board
        player = position.turn
        opponent = 2 if player == 1 else 1
        mine = self.model.evaluate(board, player, moves)
        theirs = self.model.evaluate(board, opponent, moves)
        ranked = sorted(zip(moves, mine, theirs), key=lambda item: -max(item[1], item[2]))
        return [move for move, _, _ in ranked[: self.top_k]]
