"""最小版 VCT：找“四 + 活三”这类一步双威胁。

它不是完整的连续威胁证明树，只做三件事：
  1. 当前能立刻成五 → 下成五点；
  2. 对手有立即成五点 → 堵；
  3. 对手下一手能做出“四 + 活三/双威胁” → 提前占掉那个点；
     自己能做出同样的双威胁 → 先做。

为什么叫“最小版”：
  · 不做完整 VCT 递归；
  · 只做一步双威胁检测；
  · 默认不接入产品，先在已知败局上验证。
"""

from __future__ import annotations

from ozean_v4.env.board import (
    BLACK,
    EMPTY,
    SIZE,
    Position,
    legal_moves,
    makes_five,
)
from ozean_v4.guard import (
    forced_blocks,
    immediate_wins,
    open_four_creation_points,
)


def _other(player: int) -> int:
    return BLACK if player == 2 else 2


def _board_with(position: Position, move: tuple, player: int):
    board = [list(row) for row in position.board]
    board[move[0]][move[1]] = player
    return tuple(tuple(row) for row in board)


def _winning_points(board, player: int) -> list[tuple]:
    result = []
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] == EMPTY and makes_five(board, (row, col), player):
                result.append((row, col))
    return result


def is_open_three(board, move: tuple, player: int) -> bool:
    """落子后，move 所在方向是否形成“活三”（两端都空）。"""
    row, col = move
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        count = 1
        left_open = False
        right_open = False
        step = 1
        while True:
            rr, cc = row - dr * step, col - dc * step
            if 0 <= rr < SIZE and 0 <= cc < SIZE and board[rr][cc] == player:
                count += 1
                step += 1
            else:
                left_open = (
                    0 <= rr < SIZE
                    and 0 <= cc < SIZE
                    and board[rr][cc] == EMPTY
                )
                break
        step = 1
        while True:
            rr, cc = row + dr * step, col + dc * step
            if 0 <= rr < SIZE and 0 <= cc < SIZE and board[rr][cc] == player:
                count += 1
                step += 1
            else:
                right_open = (
                    0 <= rr < SIZE
                    and 0 <= cc < SIZE
                    and board[rr][cc] == EMPTY
                )
                break
        if count == 3 and left_open and right_open:
            return True
    return False


def double_threats(position: Position, player: int) -> list[dict]:
    """返回“一步做出四 + 活三/双威胁”的落点。

    判据：
      · 落子后 player 至少有一个立即成五点（四）；
      · 同时 player 还有至少一个“下一步能形成活四”的点（活三）。
    这正是 v3 对 s800 用的 (6,7) 那类手。
    """
    result = []
    for move in legal_moves(position):
        board = _board_with(position, move, player)
        wins = _winning_points(board, player)
        if not wins:
            continue
        after = Position(board=board, turn=_other(player), last_move=move)
        open_four_moves = open_four_creation_points(after, player)
        if open_four_moves or len(wins) >= 2:
            result.append({
                "move": move,
                "wins": wins,
                "open_four_creations": open_four_moves,
                "open_three": is_open_three(board, move, player),
            })
    result.sort(key=lambda item: (-len(item["wins"]), -len(item["open_four_creations"])))
    return result


class VCTSolver:
    """一步双威胁检测器（最小版）。"""

    def find_move(self, position: Position) -> tuple | None:
        if not legal_moves(position):
            return None

        # ① 能赢先赢。
        wins = immediate_wins(position)
        if wins:
            return wins[0]

        # ② 对手能立刻成五，先堵。
        blocks = forced_blocks(position)
        if blocks:
            return blocks[0]

        opponent = _other(position.turn)

        # ③ 对手下一手能做“四 + 活三”：提前占掉那个点。
        for threat in double_threats(position, opponent):
            move = threat["move"]
            # 占掉后，确保对手没有立即成五。
            board = _board_with(position, move, position.turn)
            if not _winning_points(board, opponent):
                return move

        # ④ 自己也能做“四 + 活三”：先做。
        for threat in double_threats(position, position.turn):
            move = threat["move"]
            board = _board_with(position, move, position.turn)
            if not _winning_points(board, opponent):
                return move

        return None


def vct_move(position: Position) -> tuple | None:
    """便捷函数：最小版 VCT 的第一步。"""
    return VCTSolver().find_move(position)
