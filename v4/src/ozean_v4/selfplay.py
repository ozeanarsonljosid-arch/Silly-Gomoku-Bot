"""自博弈：让两个玩家下完一局，并记录训练样本。

一条样本是什么：
  (position, π, z)

  position : 当时还没落子的局面；
  π        : MCTS 根节点的访问分布，长度 225；
  z        : 这局最终结果，从“position 的行棋方”视角看：
             +1 赢，-1 输，0 和棋/未下完。

为什么要记录 position 而不是只记棋盘：
  训练时需要把 position 重新编码成 3×15×15；
  同时 position.turn 能告诉我们这步是谁走的，
  z 的符号必须按“当时行棋方”来定。
"""

from dataclasses import dataclass

from ozean_v4.env.board import BLACK, Position, is_over, new_game, play, winner
from ozean_v4.players import Player


@dataclass(frozen=True)
class Sample:
    """一步训练样本（z 在整局结束后回填）。"""

    position: Position
    pi: tuple[float, ...]
    z: float

    @property
    def player(self) -> int:
        """这步样本的行棋方（BLACK / WHITE）。"""
        return self.position.turn


@dataclass(frozen=True)
class GameRecord:
    """一局自博弈的完整记录。"""

    samples: tuple[Sample, ...]
    winner: int | None
    finished: bool
    plies: int


def play_game(
    black: Player,
    white: Player,
    *,
    max_plies: int = 225,
    add_noise: bool = True,
    temperature: float = 1.0,
) -> GameRecord:
    """让 black 和 white 下一整局，返回带 z 的样本。

    参数：
      black      : 执黑的玩家（需实现 choose_with_pi）；
      white      : 执白的玩家；
      max_plies  : 最多下多少手，防止异常局面无限循环；
      add_noise  : 是否给 MCTS 根节点加 Dirichlet 噪声（自博弈建议 True）；
      temperature: MCTS 落子温度（自博弈通常用 1.0 保持多样性）。

    返回：
      GameRecord：
        samples  : 每一步的 (position, π, z)；
        winner   : BLACK / WHITE / None；
        finished : 是否真正下到终局（False 表示被 max_plies 截断）；
        plies    : 实际手数。
    """
    if max_plies < 1:
        raise ValueError("max_plies 必须 >= 1")

    position = new_game()

    # 先存 (position, π)，此时还不知道最终胜负，z 暂时不填。
    pending: list[tuple[Position, tuple[float, ...]]] = []
    plies = 0

    # 只要没结束、也没到上限，就继续。
    while not is_over(position) and plies < max_plies:
        # 根据轮次选玩家：黑先，之后交替。
        player = black if position.turn == BLACK else white

        # 玩家返回落子和 MCTS 访问分布。
        move, pi = player.choose_with_pi(
            position,
            add_noise=add_noise,
            temperature=temperature,
        )

        # 记录“落子前的局面 + 这一步的 π”。
        pending.append((position, tuple(pi)))

        # play 会检查合法性，并返回新局面。
        position = play(position, move)
        plies += 1

    # 整局结束后，才知道 z。
    champion = winner(position)
    finished = is_over(position)

    samples = []
    for old_position, pi in pending:
        if not finished or champion is None:
            # 被截断，或者和棋：价值为 0。
            z = 0.0
        else:
            # z 的视角是“这步当时的行棋方”：
            # 它和最终赢家同色 → +1；否则 → -1。
            z = 1.0 if old_position.turn == champion else -1.0
        samples.append(Sample(position=old_position, pi=pi, z=z))

    return GameRecord(
        samples=tuple(samples),
        winner=champion,
        finished=finished,
        plies=plies,
    )
