"""评估：让模型和随机/固定对手打一批棋，统计胜率。

P5 的评估是“独立评估”：
  · 不记录训练样本；
  · 不加 Dirichlet 噪声；
  · 温度固定为 0（确定落子）；
  · 固定开局、交替黑白，减少先后手偏差。

和 P3 的 play_game 区别：
  play_game 为训练收集 (position, π, z)；
  play_one 只关心谁赢，不产生训练数据。
"""

from __future__ import annotations

from dataclasses import dataclass

from ozean_v4.env.board import BLACK, WHITE, new_game, is_over, play, winner
from ozean_v4.players import MCTSPlayer, RandomPlayer

# 默认固定开局：
#   黑下 (7,7)，白下 (8,8)；
#   之后双方正常下。
# 用固定开局是为了让评估可复现，也避免“谁先手谁占便宜”的随机波动。
DEFAULT_OPENINGS = (((7, 7), (8, 8)),)


@dataclass(frozen=True)
class PlayResult:
    """一局评估棋的结果。

    winner   : BLACK / WHITE / None；
    finished : 是否真正下到终局；
    plies    : 实际手数（含固定开局）。
    """

    winner: int | None
    finished: bool
    plies: int


@dataclass(frozen=True)
class EvalResult:
    """一批评估棋的结果。

    字段：
      games        : 总对局数；
      wins         : 模型赢的局数；
      losses       : 模型输的局数；
      draws        : 和棋局数；
      unfinished   : 被 max_plies 截断、没下完的局数；
      finished_games: 真正下完的局数 = wins+losses+draws；
      win_rate     : wins / finished_games（严格胜率）；
      score_rate   : (wins + 0.5*draws) / finished_games；
      colors       : 每局模型执黑还是执白；
      outcomes     : 每局结果："win"/"loss"/"draw"/"unfinished"。
    """

    games: int
    wins: int
    losses: int
    draws: int
    unfinished: int
    finished_games: int
    win_rate: float
    score_rate: float
    colors: tuple[int, ...]
    outcomes: tuple[str, ...]


def play_one(
    black,
    white,
    *,
    opening=(),
    max_plies: int = 225,
) -> PlayResult:
    """下完一局，返回 PlayResult（赢家 / 是否下完 / 手数）。

    参数：
      black     : 执黑玩家，需要有 choose(position) 方法；
      white     : 执白玩家；
      opening   : 开局固定落子序列，例如 ((7,7),(8,8))；
      max_plies : 最多多少手，防止异常局面无限循环。

    注意：
      这里不记录样本、不加噪声；
      只用于评估/对局。
    """
    if max_plies < 1:
        raise ValueError("max_plies 必须 >= 1")

    position = new_game()

    # 先按固定开局落子；开局本身也要遵守规则。
    plies = 0
    for move in opening:
        if is_over(position):
            break
        position = play(position, tuple(move))
        plies += 1

    # 开局之后，双方正常下；最多再下 max_plies 手。
    while not is_over(position) and plies < max_plies:
        # 根据轮次选玩家。
        player = black if position.turn == BLACK else white
        move = player.choose(position)
        position = play(position, move)
        plies += 1

    return PlayResult(
        winner=winner(position),
        finished=is_over(position),
        plies=plies,
    )


def evaluate(
    model_player: MCTSPlayer,
    opponent: RandomPlayer,
    *,
    games: int = 10,
    openings=DEFAULT_OPENINGS,
    max_plies: int = 225,
) -> EvalResult:
    """让模型和对手打 games 局，交替黑白，返回统计。

    参数：
      model_player : 被评估的 MCTS 玩家；
      opponent     : 基线对手（P5 先用 RandomPlayer）；
      games        : 总对局数；
      openings     : 固定开局列表；每局按 i % len(openings) 取一个；
      max_plies    : 每局最多手数。

    返回：
      EvalResult。

    交替黑白：
      i=0 模型执黑，i=1 模型执白，i=2 模型执黑……
      这样先后手优势在样本量够大时会被平均掉。
    """
    if games < 1:
        raise ValueError("games 必须 >= 1")
    if not openings:
        raise ValueError("openings 不能为空")

    wins = losses = draws = unfinished = 0
    colors: list[int] = []
    outcomes: list[str] = []

    for index in range(games):
        model_is_black = index % 2 == 0
        opening = openings[index % len(openings)]

        if model_is_black:
            model_color = BLACK
            play_result = play_one(
                model_player,
                opponent,
                opening=opening,
                max_plies=max_plies,
            )
        else:
            model_color = WHITE
            play_result = play_one(
                opponent,
                model_player,
                opening=opening,
                max_plies=max_plies,
            )

        colors.append(model_color)

        if not play_result.finished:
            unfinished += 1
            outcomes.append("unfinished")
        elif play_result.winner is None:
            draws += 1
            outcomes.append("draw")
        elif play_result.winner == model_color:
            wins += 1
            outcomes.append("win")
        else:
            losses += 1
            outcomes.append("loss")

    finished_games = wins + losses + draws
    score = wins + 0.5 * draws
    return EvalResult(
        games=games,
        wins=wins,
        losses=losses,
        draws=draws,
        unfinished=unfinished,
        finished_games=finished_games,
        win_rate=wins / finished_games if finished_games else 0.0,
        score_rate=score / finished_games if finished_games else 0.0,
        colors=tuple(colors),
        outcomes=tuple(outcomes),
    )
