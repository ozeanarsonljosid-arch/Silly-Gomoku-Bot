"""用 KataGo-Gomoku 蒸馏数据做监督预训练。

流程：
  ① 读取 dataset/fs15x_label28b 下的一小部分 shard；
  ② 转成 (position, teacher π, value z)；
  ③ 训练 v4 的 policy/value；
  ④ 在固定验证 shard 和战术题上评估；
  ⑤ 保存 weights/checkpoint。

这是“预训练”，不是自博弈：
  数据是固定的，只做监督学习。
"""

from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import torch

from ozean_v4.data.katago import load_shards
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet, OzeanNetLarge
from ozean_v4.players import MCTSPlayer
from ozean_v4.tactics import evaluate_tactics
from ozean_v4.train.loop import (
    make_batch,
    policy_loss,
    save_checkpoint,
    train,
    value_loss,
)

ROOT = Path(__file__).resolve().parents[3]      # v4/


@dataclass(frozen=True)
class KatagoPretrainConfig:
    """KataGo 蒸馏预训练配置。"""

    shards: int = 10
    val_shards: int = 2
    model_arch: str = "small"
    offset_per_shard: int = 0
    limit_per_shard: int | None = 4000
    init_weights: str | None = None
    epochs: int = 5
    batch_size: int = 16
    learning_rate: float = 1e-3
    tactical_simulations: int = 10
    seed: int = 42
    output_dir: str | None = None


def _paths(data_dir: Path, split: str, count: int) -> list[Path]:
    paths = sorted((data_dir / split).glob("data*.npz"))
    if not paths:
        raise FileNotFoundError(f"{data_dir / split} 下没有 npz")
    return paths[:count]


def _validation_metrics(model: OzeanNet, samples) -> dict:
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


def run_katago_pretrain(
    config: KatagoPretrainConfig,
    *,
    data_dir: str | Path | None = None,
    log=print,
) -> dict:
    """执行 KataGo 蒸馏预训练。"""
    if config.epochs < 1 or config.batch_size < 1:
        raise ValueError("epochs / batch_size 必须 >= 1")

    data_dir = Path(data_dir) if data_dir else (
        ROOT / "dataset" / "fs15x_label28b"
    )
    train_paths = _paths(data_dir, "train", config.shards)
    val_paths = _paths(data_dir, "val", config.val_shards)

    run_dir = Path(config.output_dir) if config.output_dir else (
        ROOT / "runs" / "katago" / time.strftime("%Y-%m-%d-%H%M%S")
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    if config.model_arch == "large":
        model = OzeanNetLarge()
    else:
        model = OzeanNet()
    if config.init_weights:
        state = torch.load(config.init_weights, map_location="cpu")
        if isinstance(state, dict) and "model" in state:
            state = state["model"]
        model.load_state_dict(state)
    optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)

    started = time.perf_counter()
    train_samples = load_shards(
        train_paths,
        offset_per_shard=config.offset_per_shard,
        limit_per_shard=config.limit_per_shard,
    )
    val_samples = load_shards(
        val_paths,
        limit_per_shard=None,
    )
    if log:
        log(f"train={len(train_samples)}  val={len(val_samples)}")

    before_val = _validation_metrics(model, val_samples)
    before_tactical = _tactical_snapshot(model, config.tactical_simulations)

    history = train(
        model,
        optimizer,
        train_samples,
        epochs=config.epochs,
        batch_size=config.batch_size,
        rng=random.Random(config.seed),
        log=None,
    )

    after_val = _validation_metrics(model, val_samples)
    after_tactical = _tactical_snapshot(model, config.tactical_simulations)

    checkpoint_path = run_dir / "checkpoint.pt"
    weights_path = run_dir / "weights.pt"
    save_checkpoint(model, optimizer, checkpoint_path, extra={
        "config": asdict(config),
        "before_val": before_val,
        "after_val": after_val,
    })
    model.save(weights_path)

    result = {
        "config": asdict(config),
        "train_samples": len(train_samples),
        "val_samples": len(val_samples),
        "history": history,
        "before_val": before_val,
        "after_val": after_val,
        "before_tactical": before_tactical,
        "after_tactical": after_tactical,
        "run_dir": str(run_dir),
        "checkpoint": str(checkpoint_path),
        "weights": str(weights_path),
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

    if log:
        log(f"val: {before_val} -> {after_val}")
        log(f"tactical: {before_tactical} -> {after_tactical}")
        log(f"产物：{run_dir}")
    return result
