"""KataGo 预训练之后：自博弈 + reference KL + KataGo 回放。

目标不是“从零强化学习”，而是：
  · 保留 KataGo 预训练先验；
  · 用自博弈适应当前 MCTS；
  · 用 KL(reference || student) 防止跑偏；
  · 混入一部分 KataGo 监督数据，防止遗忘。
"""

from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from torch.nn import functional as F

from ozean_v4.data.katago import load_shards
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet, load_model
from ozean_v4.players import MCTSPlayer
from ozean_v4.selfplay import Sample, play_game
from ozean_v4.tactics import evaluate_tactics
from ozean_v4.train.buffer import ReplayBuffer
from ozean_v4.train.loop import (
    make_batch,
    policy_loss,
    save_checkpoint,
    value_loss,
)

ROOT = Path(__file__).resolve().parents[3]      # v4/


@dataclass(frozen=True)
class KatagoRLConfig:
    """KataGo 预训练后的混合强化学习配置。"""

    rounds: int = 2
    games_per_round: int = 5
    selfplay_simulations: int = 100
    max_plies: int = 225
    train_epochs: int = 2
    batch_size: int = 16
    learning_rate: float = 1e-4
    kl_beta: float = 0.2
    katago_fraction: float = 0.25
    katago_shards: int = 2
    katago_limit_per_shard: int = 2000
    val_shards: int = 2
    tactical_simulations: int = 10
    seed: int = 42
    init_weights: str | None = None
    output_dir: str | None = None


def _paths(data_dir: Path, split: str, count: int) -> list[Path]:
    paths = sorted((data_dir / split).glob("data*.npz"))
    if not paths:
        raise FileNotFoundError(f"{data_dir / split} 下没有 npz")
    return paths[:count]


def policy_kl(
    reference: OzeanNet,
    student: OzeanNet,
    states: torch.Tensor,
    legal: torch.Tensor,
) -> torch.Tensor:
    """KL(reference || student)，只在合法点上计算。

    reference 必须是 eval 模式、且不参与梯度。
    """
    with torch.no_grad():
        ref_logits, _ = reference(states)
        ref_logits = ref_logits.masked_fill(~legal, -1e9)
        ref_probs = F.softmax(ref_logits, dim=1)

    student_logits, _ = student(states)
    student_logits = student_logits.masked_fill(~legal, -1e9)
    student_log_probs = F.log_softmax(student_logits, dim=1)

    return (
        ref_probs
        * (torch.log(ref_probs + 1e-12) - student_log_probs)
    ).sum(dim=1).mean()


def _train_epoch_hybrid(
    student: OzeanNet,
    reference: OzeanNet,
    optimizer: torch.optim.Optimizer,
    selfplay_samples: list[Sample],
    katago_samples: list[Sample],
    *,
    batch_size: int,
    katago_fraction: float,
    kl_beta: float,
    rng: random.Random,
) -> dict:
    """一个 epoch：自博弈 + KataGo 混合 batch + reference KL。"""
    if not selfplay_samples:
        raise ValueError("selfplay_samples 为空")

    n_katago = round(batch_size * katago_fraction)
    n_katago = min(n_katago, len(katago_samples)) if katago_samples else 0
    n_self = max(1, batch_size - n_katago)
    steps = max(1, len(selfplay_samples) // n_self)

    student.train()
    totals = {"policy_loss": 0.0, "value_loss": 0.0, "kl": 0.0, "total_loss": 0.0}

    for _ in range(steps):
        batch_samples = rng.sample(selfplay_samples, min(n_self, len(selfplay_samples)))
        if n_katago:
            batch_samples += rng.sample(katago_samples, min(n_katago, len(katago_samples)))

        batch = make_batch(batch_samples)
        optimizer.zero_grad()
        logits, value = student(batch.states)
        p_loss = policy_loss(logits, batch.target_pi, batch.legal)
        v_loss = value_loss(value, batch.target_z)
        kl = policy_kl(reference, student, batch.states, batch.legal)
        total = p_loss + v_loss + kl_beta * kl
        total.backward()
        optimizer.step()

        totals["policy_loss"] += float(p_loss.item())
        totals["value_loss"] += float(v_loss.item())
        totals["kl"] += float(kl.item())
        totals["total_loss"] += float(total.item())

    return {key: value / steps for key, value in totals.items()}


def _validation_metrics(model: OzeanNet, samples: list[Sample]) -> dict:
    model.eval()
    batch = make_batch(samples)
    with torch.no_grad():
        logits, value = model(batch.states)
        p_loss = policy_loss(logits, batch.target_pi, batch.legal)
        v_loss = value_loss(value, batch.target_z)
    return {
        "policy_loss": float(p_loss.item()),
        "value_loss": float(v_loss.item()),
        "total_loss": float((p_loss + v_loss).item()),
        "samples": len(samples),
    }


def _tactical_snapshot(model: OzeanNet, simulations: int) -> dict:
    evaluator = NetEvaluator(model)
    bare = evaluate_tactics(
        MCTSPlayer(evaluator, simulations=simulations, use_guard=False),
    )
    guarded = evaluate_tactics(
        MCTSPlayer(evaluator, simulations=simulations, use_guard=True),
    )
    return {
        "bare": {"passed": bare["passed"], "total": bare["total"]},
        "guard": {"passed": guarded["passed"], "total": guarded["total"]},
    }


def run_katago_rl(
    config: KatagoRLConfig,
    *,
    data_dir: str | Path | None = None,
    log=print,
) -> dict:
    """执行“预训练 → 自博弈 + KL + 回放”的混合训练。"""
    if not config.init_weights:
        raise ValueError("init_weights 必须是预训练 weights.pt")
    if not (0.0 <= config.katago_fraction < 1.0):
        raise ValueError("katago_fraction 必须在 [0,1)")

    started = time.perf_counter()

    data_dir = Path(data_dir) if data_dir else (
        ROOT / "dataset" / "fs15x_label28b"
    )
    run_dir = Path(config.output_dir) if config.output_dir else (
        ROOT / "runs" / "katago_rl" / time.strftime("%Y-%m-%d-%H%M%S")
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    student = load_model(config.init_weights)
    reference = load_model(config.init_weights)
    reference.eval()
    for parameter in reference.parameters():
        parameter.requires_grad_(False)

    optimizer = torch.optim.Adam(student.parameters(), lr=config.learning_rate)
    evaluator = NetEvaluator(student)

    val_samples = load_shards(
        _paths(data_dir, "val", config.val_shards),
        limit_per_shard=config.katago_limit_per_shard,
    )
    katago_samples = load_shards(
        _paths(data_dir, "train", config.katago_shards),
        limit_per_shard=config.katago_limit_per_shard,
    ) if config.katago_fraction > 0 else []

    buffer = ReplayBuffer(capacity=max(1000, config.games_per_round * config.max_plies))
    history: list[dict] = []
    rng = random.Random(config.seed)

    for round_index in range(1, config.rounds + 1):
        # 自博弈阶段用 eval 模式（即使当前网络没有 dropout/batchnorm）。
        student.eval()

        # 自博弈
        round_samples = 0
        for game_index in range(config.games_per_round):
            black = MCTSPlayer(
                evaluator,
                simulations=config.selfplay_simulations,
                add_noise=True,
                temperature=1.0,
                rng=random.Random(config.seed + round_index * 100 + game_index * 2),
            )
            white = MCTSPlayer(
                evaluator,
                simulations=config.selfplay_simulations,
                add_noise=True,
                temperature=1.0,
                rng=random.Random(config.seed + round_index * 100 + game_index * 2 + 1),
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

        # 混合训练
        stats = {}
        for epoch in range(config.train_epochs):
            stats = _train_epoch_hybrid(
                student,
                reference,
                optimizer,
                list(buffer.samples),
                katago_samples,
                batch_size=config.batch_size,
                katago_fraction=config.katago_fraction,
                kl_beta=config.kl_beta,
                rng=random.Random(config.seed + round_index * 10 + epoch),
            )

        val = _validation_metrics(student, val_samples)
        tactical = _tactical_snapshot(student, config.tactical_simulations)
        entry = {
            "round": round_index,
            "samples_added": round_samples,
            "train": stats,
            "val": val,
            "tactical": tactical,
        }
        history.append(entry)
        if log:
            log(
                f"round={round_index}  samples={round_samples}  "
                f"val_p={val['policy_loss']:.4f}  val_v={val['value_loss']:.4f}  "
                f"kl={stats['kl']:.4f}  bare={tactical['bare']['passed']}/8"
            )

    weights_path = run_dir / "weights.pt"
    checkpoint_path = run_dir / "checkpoint.pt"
    save_checkpoint(student, optimizer, checkpoint_path, extra={
        "config": asdict(config),
        "history": history,
    })
    student.save(weights_path)

    result = {
        "config": asdict(config),
        "history": history,
        "run_dir": str(run_dir),
        "weights": str(weights_path),
        "checkpoint": str(checkpoint_path),
        "seconds": round(time.perf_counter() - started, 1),
    }

    (run_dir / "config.json").write_text(
        json.dumps(result["config"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "history.json").write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result
