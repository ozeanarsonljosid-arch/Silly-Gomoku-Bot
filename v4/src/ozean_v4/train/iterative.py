"""迭代训练：每轮自博弈 → 训练 → 记录参数变化/验证指标 → 评估 → 早停。

和 P7 的单轮实验区别：
  P7：一次性自博弈 K 局，训练一次；
  P8-B：分成多轮，每轮 10 局，训练几 epoch，
        记录“权重变化了多少、固定验证集上的损失、策略 KL”，
        每 3 轮做一次固定评估，评估不升就早停。

为什么要这样：
  · 自博弈目标随网络变化，单轮训练很难看出趋势；
  · 参数变化本身不是收敛的充分条件，所以只作为诊断；
  · 早停看“固定评估”，不看训练 loss。
"""

from __future__ import annotations

import json
import math
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from torch.nn import functional as F

from ozean_v4.eval import evaluate
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet, load_model
from ozean_v4.players import MCTSPlayer, RandomPlayer
from ozean_v4.selfplay import Sample, play_game
from ozean_v4.train.buffer import ReplayBuffer
from ozean_v4.train.loop import (
    make_batch,
    policy_loss,
    save_checkpoint,
    train,
    value_loss,
)

ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class IterativeConfig:
    """迭代训练的全部参数。

    rounds              : 最多训练多少轮；
    games_per_round     : 每轮自博弈多少局；
    selfplay_simulations: 自博弈每步 MCTS 模拟数；
    train_epochs        : 每轮在 Buffer 上训练几 epoch；
    batch_size          : 训练 batch；
    validation_games    : 固定验证集来自几局自博弈（不参与训练）；
    validation_simulations: 生成验证集时的模拟数；
    eval_every_rounds   : 每几轮做一次固定评估；
    eval_games          : 每次评估多少局；
    eval_simulations    : 评估时每步模拟数；
    max_plies           : 自博弈/验证每局最多手数；
    eval_max_plies      : 评估每局最多手数；
    learning_rate       : Adam 学习率；
    patience            : 连续几次评估不升就早停；
    seed                : 随机种子；
    init_weights        : 起始权重；None 时随机初始化；
                          预训练后可以填 pretrain/.../weights.pt；
    output_dir          : 产物目录。
    """

    rounds: int = 8
    games_per_round: int = 10
    selfplay_simulations: int = 20
    train_epochs: int = 5
    batch_size: int = 16
    validation_games: int = 2
    validation_simulations: int = 10
    eval_every_rounds: int = 3
    eval_games: int = 20
    eval_simulations: int = 20
    max_plies: int = 225
    eval_max_plies: int = 225
    learning_rate: float = 1e-3
    patience: int = 3
    seed: int = 0
    init_weights: str | None = None
    output_dir: str | None = None


def _validate(config: IterativeConfig) -> None:
    """参数检查；不合法尽早报错。"""
    positive = {
        "rounds": config.rounds,
        "games_per_round": config.games_per_round,
        "selfplay_simulations": config.selfplay_simulations,
        "train_epochs": config.train_epochs,
        "batch_size": config.batch_size,
        "validation_games": config.validation_games,
        "validation_simulations": config.validation_simulations,
        "eval_every_rounds": config.eval_every_rounds,
        "eval_games": config.eval_games,
        "eval_simulations": config.eval_simulations,
        "max_plies": config.max_plies,
        "eval_max_plies": config.eval_max_plies,
        "patience": config.patience,
    }
    for name, value in positive.items():
        if value < 1:
            raise ValueError(f"{name} 必须 >= 1")


def snapshot_weights(model: OzeanNet) -> dict[str, torch.Tensor]:
    """复制一份参数快照（CPU tensor）。

    用途：
      · 训练前保存；
      · 训练后和快照比较，算参数变化；
      · 早停时恢复到 best。
    """
    return {
        name: parameter.detach().clone()
        for name, parameter in model.named_parameters()
    }


def restore_weights(model: OzeanNet, snapshot: dict[str, torch.Tensor]) -> None:
    """把参数恢复到快照。"""
    with torch.no_grad():
        for name, parameter in model.named_parameters():
            parameter.copy_(snapshot[name])


def relative_weight_change(
    model: OzeanNet,
    before: dict[str, torch.Tensor],
) -> tuple[float, float]:
    """计算训练前后参数变化。

    返回：
      relative : ||θ_new − θ_old||_2 / (||θ_old||_2 + 1e-12)
      max_abs  : 所有参数里最大的绝对变化

    注意：
      relative 只是诊断信号；
      它小不等于“棋力收敛”，可能只是学习率小。
    """
    diff_sq = 0.0
    base_sq = 0.0
    max_abs = 0.0

    with torch.no_grad():
        for name, parameter in model.named_parameters():
            old = before[name]
            diff = parameter - old
            diff_sq += float((diff * diff).sum())
            base_sq += float((old * old).sum())
            max_abs = max(max_abs, float(diff.abs().max()))

    relative = math.sqrt(diff_sq) / (math.sqrt(base_sq) + 1e-12)
    return relative, max_abs


def collect_validation_samples(
    model: OzeanNet,
    evaluator: NetEvaluator,
    *,
    games: int,
    simulations: int,
    max_plies: int,
    seed: int,
) -> list[Sample]:
    """生成固定验证集。

    验证集不进入 ReplayBuffer；
    它只用来观察“网络对这些固定目标的拟合程度”。

    注意：
      验证集的 π/z 是生成时旧网络的搜索结果；
      它不是“绝对正确答案”，只是固定的诊断标尺。
    """
    model.eval()
    samples: list[Sample] = []

    for index in range(games):
        black = MCTSPlayer(
            evaluator,
            simulations=simulations,
            add_noise=False,
            temperature=0.0,
            rng=random.Random(seed + index * 2),
        )
        white = MCTSPlayer(
            evaluator,
            simulations=simulations,
            add_noise=False,
            temperature=0.0,
            rng=random.Random(seed + index * 2 + 1),
        )
        record = play_game(
            black,
            white,
            max_plies=max_plies,
            add_noise=False,
            temperature=0.0,
        )
        samples.extend(record.samples)

    if not samples:
        raise RuntimeError("验证集为空")
    return samples


def validation_metrics(
    model: OzeanNet,
    samples: list[Sample],
) -> tuple[float, float, torch.Tensor]:
    """在固定验证集上算 policy loss、value loss、policy 概率。

    返回：
      policy_loss : 标量；
      value_loss  : 标量；
      probs       : (N,225) 的 softmax 概率（已 mask），给 KL 用。
    """
    model.eval()
    batch = make_batch(samples)

    with torch.no_grad():
        logits, value = model(batch.states)
        p_loss = policy_loss(logits, batch.target_pi, batch.legal)
        v_loss = value_loss(value, batch.target_z)

        masked_logits = logits.masked_fill(~batch.legal, -1e9)
        probs = F.softmax(masked_logits, dim=1)

    return float(p_loss.item()), float(v_loss.item()), probs


def policy_kl(old_probs: torch.Tensor, new_probs: torch.Tensor) -> float:
    """新旧策略在验证集上的平均 KL(old || new)。

    意义：
      KL 小 → 策略没怎么变；
      KL 大 → 这一轮训练明显改变了落子倾向。
    """
    eps = 1e-12
    kl = (old_probs * (torch.log(old_probs + eps) - torch.log(new_probs + eps))).sum(dim=1)
    return float(kl.mean().item())


def run_iterative_experiment(config: IterativeConfig, *, log=print) -> dict:
    """执行迭代训练，返回结果字典。"""
    _validate(config)
    started = time.perf_counter()

    run_dir = Path(config.output_dir) if config.output_dir else (
        ROOT / "runs" / "iterative" / time.strftime("%Y-%m-%d-%H%M%S")
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    seed = config.seed
    if config.init_weights:
        model = load_model(config.init_weights)
    else:
        model = OzeanNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)
    evaluator = NetEvaluator(model)

    # 固定验证集：第一轮之前生成，之后不变。
    validation_samples = collect_validation_samples(
        model,
        evaluator,
        games=config.validation_games,
        simulations=config.validation_simulations,
        max_plies=config.max_plies,
        seed=seed + 1000,
    )

    # 固定评估种子：每轮评估都用同一组随机玩家/开局，便于比较。
    def make_eval_player() -> MCTSPlayer:
        model.eval()
        return MCTSPlayer(
            evaluator,
            simulations=config.eval_simulations,
            rng=random.Random(seed + 1),
        )

    buffer = ReplayBuffer(capacity=max(1000, config.games_per_round * config.max_plies))
    history: list[dict] = []
    best_snapshot: dict[str, torch.Tensor] | None = None
    best_score = -1.0
    no_improve = 0
    stopped_early = False

    for round_index in range(1, config.rounds + 1):
        model.eval()

        # ── ① 自博弈 ──────────────────────────────────────────
        round_samples = 0
        for game_index in range(config.games_per_round):
            black = MCTSPlayer(
                evaluator,
                simulations=config.selfplay_simulations,
                add_noise=True,
                temperature=1.0,
                rng=random.Random(seed + round_index * 100 + game_index * 2),
            )
            white = MCTSPlayer(
                evaluator,
                simulations=config.selfplay_simulations,
                add_noise=True,
                temperature=1.0,
                rng=random.Random(seed + round_index * 100 + game_index * 2 + 1),
            )
            record = play_game(
                black,
                white,
                max_plies=config.max_plies,
                add_noise=True,
                temperature=1.0,
            )
            buffer.add(record.samples)
            round_samples += len(record.samples)

        # ── ② 训练前：快照 + 旧策略概率 ────────────────────────
        before = snapshot_weights(model)
        old_p, old_v, old_probs = validation_metrics(model, validation_samples)

        # ── ③ 训练 ────────────────────────────────────────────
        train_history = train(
            model,
            optimizer,
            list(buffer.samples),
            epochs=config.train_epochs,
            batch_size=config.batch_size,
            rng=random.Random(seed + round_index * 10),
            log=None,
        )

        # ── ④ 训练后：参数变化 + 验证指标 + KL ─────────────────
        relative, max_abs = relative_weight_change(model, before)
        new_p, new_v, new_probs = validation_metrics(model, validation_samples)
        kl = policy_kl(old_probs, new_probs)

        entry = {
            "round": round_index,
            "samples_added": round_samples,
            "weight_relative": round(relative, 8),
            "weight_max_abs": round(max_abs, 8),
            "val_policy_before": round(old_p, 6),
            "val_value_before": round(old_v, 6),
            "val_policy_after": round(new_p, 6),
            "val_value_after": round(new_v, 6),
            "policy_kl": round(kl, 6),
            "train_last_total": round(train_history[-1]["total_loss"], 6),
        }

        if log:
            log(
                f"round={round_index:>2}  "
                f"Δw={relative:.2e}  "
                f"val_p={new_p:.4f}  val_v={new_v:.4f}  KL={kl:.4f}"
            )

        # ── ⑤ 固定评估 + 早停 ─────────────────────────────────
        if round_index % config.eval_every_rounds == 0:
            eval_result = evaluate(
                make_eval_player(),
                RandomPlayer(rng=random.Random(seed + 2)),
                games=config.eval_games,
                max_plies=config.eval_max_plies,
            )
            entry["eval"] = asdict(eval_result)
            score = eval_result.score_rate

            if score > best_score:
                best_score = score
                best_snapshot = snapshot_weights(model)
                no_improve = 0
                save_checkpoint(
                    model,
                    optimizer,
                    run_dir / "best.pt",
                    extra={"round": round_index, "score_rate": score},
                )
            else:
                no_improve += 1

            if log:
                log(
                    f"  eval: {eval_result.wins} 胜 / {eval_result.losses} 负 "
                    f"/ {eval_result.draws} 和  score={score:.3f}"
                )

            if no_improve >= config.patience:
                stopped_early = True
                history.append(entry)
                if log:
                    log(f"早停：连续 {no_improve} 次评估没有提升")
                break

        history.append(entry)

    # 早停：恢复到评估最好的权重；否则保留最后一轮。
    if stopped_early and best_snapshot is not None:
        restore_weights(model, best_snapshot)

    checkpoint_path = run_dir / "checkpoint.pt"
    weights_path = run_dir / "weights.pt"
    save_checkpoint(
        model,
        optimizer,
        checkpoint_path,
        extra={"best_score": best_score, "stopped_early": stopped_early},
    )
    model.save(weights_path)

    elapsed = time.perf_counter() - started
    result = {
        "config": asdict(config),
        "rounds_done": len(history),
        "stopped_early": stopped_early,
        "best_score_rate": best_score,
        "history": history,
        "run_dir": str(run_dir),
        "checkpoint": str(checkpoint_path),
        "weights": str(weights_path),
        "seconds": round(elapsed, 1),
    }

    (run_dir / "history.json").write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "config.json").write_text(
        json.dumps(result["config"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if log:
        log(f"产物：{run_dir}")
        log(f"用时：{elapsed:.1f} 秒")

    return result
