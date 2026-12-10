"""评估：训练前 vs 训练后，对**固定对手**（随机玩家）的胜率。

为什么需要它（decisions D25）：
    训练误差会被"对手变强"推高，不能用来判断棋力是否提升。
    要回答"学没学会"，必须换一个不随训练变化的裁判：
        固定对手 + 固定局数 + 固定种子 → 胜率可比较。

口径：
    · 对手：在候选点里等概率随机挑（不学习、不变强）
    · 策略方黑白各半（避免先手优势污染胜率）
    · mode="greedy"：ε=0，只挑最高分（可复现，报告主口径）
    · mode="sampled"：实战抽样（护栏 + 截断 + softmax），参考口径

用法：
    python -m gomoku_v2.rl.linear.evaluate --games 300
    python -m gomoku_v2.rl.linear.evaluate --games 300 --weights <weights.json>
"""

import argparse
import random

from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.result import is_over, winner
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.features import BLACK, WHITE
from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.policy import choose, choose_soft

MODES = ("greedy", "sampled")


def play_one(model, rng, policy_color, mode: str = "greedy",
             opponent_model=None, opponent_epsilon: float = 0.0):
    """下完一局，返回赢家（1 / 2 / None）。

    参数：
        model            LinearModel（只读）
        rng              random.Random（固定种子可复现）
        policy_color     策略方执黑(1)还是执白(2)
        mode             "greedy" 或 "sampled"
        opponent_model   对手模型；None = 随机玩家（默认）
        opponent_epsilon 对手模型的探索率（对手也开战术护栏）

    返回：
        1 / 2 / None
    """
    if mode not in MODES:
        raise ValueError(f"未知模式：{mode}")


    position = new_game()
    our_moves = 0

    while not is_over(position):
        options = candidates(position.board, radius=3)
        if position.turn == policy_color:
            if mode == "greedy":
                move = choose(model, position.board, position.turn, options,
                              rng, epsilon=0.0)
            else:
                move = choose_soft(model, position.board, position.turn, options,
                                   rng, ply=our_moves)
            our_moves += 1
        elif opponent_model is None:
            move = rng.choice(options)      # 随机对手：候选点里等概率随机
        else:
            move = choose(opponent_model, position.board, position.turn, options,
                          rng, epsilon=opponent_epsilon)
        position = play(position, move)

    return winner(position)


def evaluate(model: LinearModel, games: int = 300, seed: int = 0,
             mode: str = "greedy", opponent_model=None,
             opponent_epsilon: float = 0.0) -> dict:
    """黑白各半，统计策略方对固定对手的胜/负/和。

    参数：
        model            LinearModel（只读）
        games            局数
        seed             随机种子（同种子 → 同一批对局）
        mode             "greedy" 或 "sampled"
        opponent_model   对手模型；None = 随机玩家（默认）
        opponent_epsilon 对手模型的探索率

    返回 dict：
        "games" / "mode"
        "wins" / "losses" / "draws"
        "win_rate" / "loss_rate" / "draw_rate"

    异常：
        ValueError  mode 不认识，或 games <= 0
    """
    if mode not in MODES:
        raise ValueError(f"未知模式：{mode}")
    if games <= 0:
        raise ValueError(f"games 必须为正，收到 {games}")

    rng = random.Random(seed)
    wins = losses = draws = 0

    for index in range(games):
        policy_color = BLACK if index % 2 == 0 else WHITE
        champion = play_one(model, rng, policy_color, mode,
                            opponent_model=opponent_model,
                            opponent_epsilon=opponent_epsilon)
        if champion is None:
            draws += 1
        elif champion == policy_color:
            wins += 1
        else:
            losses += 1

    if opponent_model is None:
        opponent_label = "随机玩家（候选点等概率）"
    else:
        opponent_label = f"模型对手（ε={opponent_epsilon}）"

    return {
        "games": games,
        "mode": mode,
        "opponent": opponent_label,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": wins / games,
        "loss_rate": losses / games,
        "draw_rate": draws / games,
    }


def format_result(label: str, result: dict) -> str:
    """一行文字汇总，供命令行打印。"""
    return (f"{label}  vs  {result.get('opponent', '随机玩家')}"
            f"　{result['games']} 局（{result['mode']}）："
            f"胜 {result['wins']:>3} / 负 {result['losses']:>3} / 和 {result['draws']:>3}"
            f"　胜率 {result['win_rate']:.1%}")


def main() -> int:
    """命令行入口：--games / --seed / --mode / --weights。"""
    parser = argparse.ArgumentParser(description="线性模型对固定随机对手的评估")
    parser.add_argument("--games", type=int, default=300)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--mode", choices=MODES, default="greedy")
    parser.add_argument("--weights", default=None, help="weights.json 路径；不给则用 v1 初值")
    args = parser.parse_args()

    model = LinearModel.load(args.weights) if args.weights else LinearModel()
    label = "训练后" if args.weights else "训练前(初值)"
    print(format_result(label, evaluate(model, args.games, args.seed, args.mode)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
