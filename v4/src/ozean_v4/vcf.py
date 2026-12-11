"""VCF：连续冲四（Victory by Continuous Fours）战术搜索。

只处理“每一步都做四”的强制线：
  我方做四 → 对手必须堵唯一成五点 → 我方继续做四 → ...
  直到对手有两个成五点，或我方直接成五。

它不是完整棋力：
  · 不处理普通布局/活三；
  · 不处理 VCT（连续活三）；
  · 只作为 MCTS 前的战术求解器。
"""

from __future__ import annotations

import time

from ozean_v4.env.board import (
    BLACK,
    EMPTY,
    SIZE,
    Position,
    legal_moves,
    makes_five,
    winner,
)


def _other(player: int) -> int:
    return BLACK if player == 2 else 2


def _board_with(position: Position, move: tuple, player: int):
    board = [list(row) for row in position.board]
    board[move[0]][move[1]] = player
    return tuple(tuple(row) for row in board)


def _winning_points(board, player: int, exclude=None) -> list[tuple]:
    """player 下一步能成五的所有点。"""
    result = []
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] != EMPTY:
                continue
            if exclude is not None and (row, col) == exclude:
                continue
            if makes_five(board, (row, col), player):
                result.append((row, col))
    return result


def four_moves(position: Position, player: int) -> list[tuple[tuple, int]]:
    """返回 (落点, 做四后 player 的成五点数量)。

    这里的“四”= 下一步至少有一个成五点；
    成五点数量 >= 2 就是活四/双四，对手挡不住。
    """
    result = []
    for move in legal_moves(position):
        board = _board_with(position, move, player)
        wins = _winning_points(board, player)
        if wins:
            result.append((move, len(wins)))
    result.sort(key=lambda item: -item[1])
    return result


class VCFSolver:
    """深度/时间受限的连续冲四搜索。"""

    def __init__(self, *, max_depth: int = 8, time_limit_ms: int = 200) -> None:
        self.max_depth = max_depth
        self.time_limit_ms = time_limit_ms

    def find_move(self, position: Position) -> tuple | None:
        """找到 VCF 的第一步；没有强制胜返回 None。"""
        sequence = self.solve(position)
        return sequence[0] if sequence else None

    def solve(self, position: Position) -> list[tuple] | None:
        """返回一条 VCF 获胜序列；没有返回 None。"""
        if winner(position) is not None:
            return None

        self.deadline = time.perf_counter() + self.time_limit_ms / 1000.0
        self.nodes = 0
        return self._search(position, depth=0)

    def _timeout(self) -> bool:
        return time.perf_counter() > self.deadline

    def _search(self, position: Position, depth: int) -> list[tuple] | None:
        """轮到我方走：只考虑能做四的强制手。"""
        if self._timeout() or depth >= self.max_depth:
            return None

        player = position.turn
        opponent = _other(player)

        own_wins = _winning_points(position.board, player)
        if own_wins:
            return [own_wins[0]]

        # 对手已经有立即成五：我方不能忽略，VCF 不负责这种局面。
        if _winning_points(position.board, opponent):
            return None

        for move, win_count in four_moves(position, player):
            self.nodes += 1
            board = _board_with(position, move, player)
            wins = _winning_points(board, player)

            # 做四后自己已经有 >=2 个成五点：对手挡不住，直接赢。
            if len(wins) >= 2:
                return [move]

            # 单四：对手必须堵唯一成五点。
            block = wins[0]
            opp_wins = _winning_points(board, opponent)
            if opp_wins:
                # 对手能先成五，或者能抢掉这个点并赢，这条线不成立。
                return None

            after_block = _board_with(
                Position(board=board, turn=opponent),
                block,
                opponent,
            )
            blocked = Position(
                board=after_block,
                turn=player,
                last_move=block,
            )
            rest = self._search(blocked, depth + 1)
            if rest is not None:
                return [move, block] + rest

        return None


def vcf_move(position: Position, *, max_depth: int = 8, time_limit_ms: int = 200) -> tuple | None:
    """便捷函数：找 VCF 第一步。"""
    return VCFSolver(
        max_depth=max_depth,
        time_limit_ms=time_limit_ms,
    ).find_move(position)
