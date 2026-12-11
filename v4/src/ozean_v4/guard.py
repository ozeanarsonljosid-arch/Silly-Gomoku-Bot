"""战术护栏：在 MCTS 搜索前，先处理“立刻能赢 / 必须堵”的点。

为什么需要：
  MCTS 在 15×15 上要面对 225 个合法点；
  如果每步只模拟几十次，它可能根本访问不到“立刻成五”或“必须堵”的点。
  这不是搜索算法错，而是小预算下的覆盖问题。

护栏只做两件事，顺序不能反：
  ① 当前行棋方能立刻成五 → 直接下成五点（能赢先赢）；
  ② 否则对手有立刻成五点 → 必须堵（先别输）。

护栏不处理：
  · 活三、双三、做四等更远的战术（交给 MCTS）；
  · 两个同时成五的对手（堵不住，只能选一个）。

护栏是产品层：
  它让 bot 不犯最低级错误，
  但不代表网络/MCTS 本身变强。
"""

from __future__ import annotations

from ozean_v4.env.board import (
    BLACK,
    SIZE,
    WHITE,
    is_over,
    legal_moves,
    makes_five,
)


def _opponent(player: int) -> int:
    """黑的反面是白，白的反面是黑。"""
    return WHITE if player == BLACK else BLACK


def immediate_wins(position) -> list[tuple]:
    """当前行棋方“一步成五”的所有落点。

    返回：
      [(row, col), ...]；没有就返回空列表。

    注意：
      position 必须是“当前还没结束”的局面；
      已占格不会出现在 legal_moves 里。
    """
    player = position.turn
    return [
        move
        for move in legal_moves(position)
        if makes_five(position.board, move, player)
    ]


def forced_blocks(position) -> list[tuple]:
    """对手“一步成五”的所有落点（当前行棋方必须堵）。

    返回：
      [(row, col), ...]；没有就返回空列表。
    """
    opponent = _opponent(position.turn)
    return [
        move
        for move in legal_moves(position)
        if makes_five(position.board, move, opponent)
    ]


def tactical_move(position) -> tuple | None:
    """返回护栏强制的一步；没有强制步就返回 None。

    顺序：
      ① 自己能赢 → 立刻赢；
      ② 对手能赢 → 堵一个；
      ③ 否则 None，交给 MCTS。
    """
    if is_over(position):
        return None

    wins = immediate_wins(position)
    if wins:
        # 有多个成五点就选第一个；能赢即可，不必挑。
        return wins[0]

    blocks = forced_blocks(position)
    if blocks:
        # 如果对手有两个成五点，其实堵不住；
        # 这里先堵一个，让局面继续，MCTS 再处理残局。
        return blocks[0]

    return None


def guard_pi(move: tuple) -> list[float]:
    """把护栏选中的一步转成 one-hot π。

    为什么需要 π：
      自博弈记录的是 (position, π, z)；
      护栏直接落子时也要给一个 π，
      否则训练样本缺一条。
    """
    row, col = move
    pi = [0.0] * (SIZE * SIZE)
    pi[row * SIZE + col] = 1.0
    return pi
