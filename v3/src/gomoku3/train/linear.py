"""train/linear.py —— 线性模型训练（自博弈 + MC 更新 + 早停）。

唯一职责：把"对局结果"变成 64 个权重的更新，并在评估不升时停下。
不碰网页、不碰 API；产物只写 runs/train/ 下。
"""

import json
import random
import time
from pathlib import Path

from gomoku3.engine import guard
from gomoku3.engine.decode import greedy
from gomoku3.env.board import is_over, new_game, play, winner
from gomoku3.env.candidates import CENTER_OPENING, candidates
from gomoku3.models.linear import features
from gomoku3.models.linear.model import NORMALIZER, LinearModel

ALPHA = 0.01
EPSILON_START = 0.2
EPSILON_MIN = 0.01
EPSILON_DECAY = 0.999
EARLY_STOP_PATIENCE = 3
ACCEPT_RATE = 0.55          # 超过它才算"学习有效"；只做记录，不自动替换正式权重

ROOT = Path(__file__).resolve().parents[3]   # v3/


def epsilon_at(episode: int) -> float:
    """训练探索率：0.2 随局数衰减到 0.01。"""
    return max(EPSILON_MIN, EPSILON_START * EPSILON_DECAY ** episode)


def update(model, board, move, player, target, alpha: float = ALPHA) -> float:
    """用一条样本更新权重，返回 |误差|。

    注意：梯度是 g = f / 572（不是原始计数），否则步长会被放大 572 倍。
    """
    raw = features.move_features(board, move, player)
    gradient = [value / NORMALIZER for value in raw]
    q = sum(w * g for w, g in zip(model.weights, gradient))
    delta = target - q
    model.set_weights(tuple(
        w + alpha * delta * g for w, g in zip(model.weights, gradient)
    ))
    return abs(delta)


class _EpsilonTeacher:
    """老师：护栏优先，按 ε 随机，否则用搜索 Agent。"""

    def __init__(self, agent, epsilon: float, rng) -> None:
        self.agent = agent
        self.epsilon = epsilon
        self.rng = rng

    def choose(self, position):
        moves = candidates(position.board, 3)
        forced = guard.forced_move(position, moves)
        if forced is not None:
            return tuple(forced)
        if self.epsilon > 0 and self.rng.random() < self.epsilon:
            return tuple(moves[self.rng.randrange(len(moves))])
        return tuple(self.agent.choose(position))


def _best_move(model, position, moves):
    return greedy(moves, model.evaluate(position.board, position.turn, moves))


def _play(model, policy_color: int, epsilon: float, rng, max_plies: int = 225,
          opponent=None):
    """自博弈一局：只记录 policy_color 那一方的样本。

    opponent 为 None 时双方都用当前模型；否则非 policy 方走 opponent.choose()。
    """
    position = new_game()
    samples = []
    plies = 0

    while not is_over(position) and plies < max_plies:
        moves = candidates(position.board, 3)
        if not moves:
            break
        forced = guard.forced_move(position, moves)
        if forced is not None:
            move = forced
        elif position.turn == policy_color:
            if rng.random() < epsilon:
                move = tuple(moves[rng.randrange(len(moves))])
            else:
                move = _best_move(model, position, moves)
        elif opponent is not None:
            move = tuple(opponent.choose(position))
        else:
            move = _best_move(model, position, moves)

        if position.turn == policy_color:
            samples.append((position.board, tuple(move), policy_color))
        position = play(position, move)
        plies += 1

    champion = winner(position)
    if champion is None:
        target = 0.0
    else:
        target = 1.0 if champion == policy_color else -1.0
    return samples, target


def evaluate(model, opponent, games: int, rng) -> dict:
    """对固定对手评估：交替黑白，随机开局。"""
    from gomoku3.play import play_one
    from gomoku3.players.agent import Agent

    us = Agent(model, "greedy")
    them = Agent(opponent, "greedy")
    wins = losses = draws = 0
    center = list(CENTER_OPENING)

    for index in range(games):
        first = rng.choice(center)
        second = rng.choice([m for m in center if m != first])
        opening = (first, second)
        if index % 2 == 0:
            record = play_one(us, them, opening=opening)
            ours = record.result == "black_win"
            theirs = record.result == "white_win"
        else:
            record = play_one(them, us, opening=opening)
            ours = record.result == "white_win"
            theirs = record.result == "black_win"

        if record.result == "draw":
            draws += 1
        elif ours:
            wins += 1
        elif theirs:
            losses += 1

    return {"games": games, "wins": wins, "losses": losses, "draws": draws,
            "win_rate": wins / games if games else 0.0}


def train(model=None, games: int = 1200, seed: int = 0, alpha: float = ALPHA,
          snapshot_every: int = 100, eval_games: int = 100,
          accept_games: int = 300, early_stop: bool = True,
          opponent: str = "self", teacher_budget_ms: int = 2000,
          teacher_max_depth: int = 6, teacher_epsilon: float = 0.0,
          out_dir=None, log=print) -> dict:
    """训练并返回摘要；产物写到 runs/train/<时间戳>/。"""
    rng = random.Random(seed)
    model = model if model is not None else LinearModel()
    frozen_start = LinearModel(model.weights)

    teacher = None
    if opponent == "teacher":
        from gomoku3.players.agent import Agent
        teacher_path = ROOT / "data" / "models" / "linear-v3-default" / "weights.json"
        teacher = Agent(LinearModel.load(teacher_path), "search",
                        budget_ms=teacher_budget_ms, max_depth=teacher_max_depth,
                        sample_search=False, rng=random.Random(seed + 1))
        if teacher_epsilon > 0:
            teacher = _EpsilonTeacher(teacher, teacher_epsilon, random.Random(seed + 2))
    elif opponent != "self":
        raise ValueError(f"未知 opponent: {opponent}")

    run_dir = Path(out_dir) if out_dir is not None else (
        ROOT / "runs" / "train" / time.strftime("%Y-%m-%d-%H%M%S"))
    run_dir.mkdir(parents=True, exist_ok=True)

    history = []
    best_rate = -1.0                # 训练过程中观察到的最好胜率（不是基线）
    start_weights = model.weights   # 起点，用于最终判断"有没有进步"
    best_weights = model.weights
    failures = 0
    started = time.perf_counter()

    for episode in range(1, games + 1):
        epsilon = epsilon_at(episode)
        policy_color = 1 if episode % 2 == 1 else 2
        samples, target = _play(model, policy_color, epsilon, rng, opponent=teacher)

        errors = [update(model, board, move, player, target, alpha)
                  for board, move, player in samples]

        if episode % snapshot_every == 0:
            model.save(run_dir / "weights.json", meta={"episode": episode})
            stats = evaluate(model, frozen_start, eval_games, rng)
            history.append({
                "episode": episode,
                "epsilon": round(epsilon, 4),
                "samples": len(samples),
                "mean_abs_error": round(sum(errors) / len(errors), 5) if errors else None,
                "win_rate": round(stats["win_rate"], 4),
                "wins": stats["wins"],
                "losses": stats["losses"],
            })
            with (run_dir / "history.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(history[-1], ensure_ascii=False) + "\n")
            if log:
                log(f"ep={episode:>4}  ε={epsilon:.3f}  "
                    f"err={history[-1]['mean_abs_error']}  "
                    f"vs_start={stats['win_rate']:.1%}")

            if stats["win_rate"] > best_rate + 1e-9:
                best_rate = stats["win_rate"]
                best_weights = model.weights
                model.save(run_dir / "best.json", meta={"episode": episode,
                                                        "win_rate": best_rate})
                failures = 0
            else:
                failures += 1

            if early_stop and failures >= EARLY_STOP_PATIENCE:
                if log:
                    log(f"早停：连续 {failures} 次没有超过最好成绩")
                break

    # 用更大的局数复核"最好权重"，避免 100 局的噪声被当成进步
    candidate = LinearModel(best_weights)
    final_check = evaluate(candidate, LinearModel(start_weights), accept_games, rng)
    accepted = final_check["win_rate"] > ACCEPT_RATE
    if accepted:
        model = candidate
    else:
        model.set_weights(start_weights)
    model.save(run_dir / "final.json", meta={"best_win_rate": best_rate,
                                             "final_check": final_check,
                                             "accepted": accepted})

    elapsed = time.perf_counter() - started
    config = {
        "games_requested": games,
        "snapshot_every": snapshot_every,
        "eval_games": eval_games,
        "accept_games": accept_games,
        "alpha": alpha,
        "seed": seed,
        "early_stop": early_stop,
        "opponent": opponent,
        "teacher_budget_ms": teacher_budget_ms,
        "teacher_max_depth": teacher_max_depth,
        "teacher_epsilon": teacher_epsilon,
        "best_win_rate": round(best_rate, 4),
        "final_check": final_check,
        "accepted": accepted,
        "accept_threshold": ACCEPT_RATE,
        "episodes_done": history[-1]["episode"] if history else 0,
        "seconds": round(elapsed, 1),
    }
    (run_dir / "config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"run_dir": str(run_dir), "history": history, "config": config}
