"""预训练：用 v3 老师给 v4 做 supervised warm-start。

流程：
  ① 用当前 v4（随机网络）自博弈少量局，收集局面和终局 z；
  ② 对每个局面，让 v3 + 搜索给出 225 维 teacher π；
  ③ 用 (position, teacher π, z) 训练 v4 的 policy/value；
  ④ 保存 checkpoint/weights，并记录训练前后的战术题通过率。

这不是最终训练：
  预训练只给网络一个比随机更好的起点；
  之后还要自博弈/scaling。
"""

from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import torch

from ozean_v4.eval import evaluate
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet
from ozean_v4.players import MCTSPlayer, RandomPlayer
from ozean_v4.pretrain.teacher import V3Teacher
from ozean_v4.selfplay import Sample, play_game
from ozean_v4.tactics import evaluate_tactics
from ozean_v4.train.loop import save_checkpoint, train

ROOT = Path(__file__).resolve().parents[3]      # v4/


@dataclass(frozen=True)
class PretrainConfig:
    """预训练配置。

    games                 : 用 v4 自博弈几局来收集局面；
    selfplay_simulations  : 收集局面时每步 MCTS 模拟数；
    max_plies             : 每局最多手数；
    teacher_budget_ms     : 老师搜索时间预算；
    teacher_depth         : 老师搜索深度；
    teacher_top_k         : 老师根节点保留多少候选；
    epochs                : 预训练 epoch；
    batch_size            : batch；
    learning_rate         : Adam 学习率；
    tactical_simulations  : 训练前后战术题用的模拟数；
    seed                  : 随机种子；
    output_dir            : 产物目录。
    """

    games: int = 4
    selfplay_simulations: int = 10
    max_plies: int = 225
    teacher_budget_ms: int = 200
    teacher_depth: int = 4
    teacher_top_k: int = 12
    epochs: int = 10
    batch_size: int = 16
    learning_rate: float = 1e-3
    tactical_simulations: int = 10
    seed: int = 42
    output_dir: str | None = None


def _validate(config: PretrainConfig) -> None:
    positive = {
        "games": config.games,
        "selfplay_simulations": config.selfplay_simulations,
        "max_plies": config.max_plies,
        "teacher_budget_ms": config.teacher_budget_ms,
        "teacher_depth": config.teacher_depth,
        "teacher_top_k": config.teacher_top_k,
        "epochs": config.epochs,
        "batch_size": config.batch_size,
        "tactical_simulations": config.tactical_simulations,
    }
    for name, value in positive.items():
        if value < 1:
            raise ValueError(f"{name} 必须 >= 1")


def collect_positions(config: PretrainConfig) -> list[Sample]:
    """用 v4 当前（随机）网络自博弈，收集局面和 z。

    注意：
      这里只使用 position 和 z；
      原来的 π 会被老师标签替换。
    """
    model = OzeanNet()
    evaluator = NetEvaluator(model)
    samples: list[Sample] = []

    for index in range(config.games):
        black = MCTSPlayer(
            evaluator,
            simulations=config.selfplay_simulations,
            add_noise=False,
            temperature=0.0,
            rng=random.Random(config.seed + index * 2),
        )
        white = MCTSPlayer(
            evaluator,
            simulations=config.selfplay_simulations,
            add_noise=False,
            temperature=0.0,
            rng=random.Random(config.seed + index * 2 + 1),
        )
        record = play_game(
            black,
            white,
            max_plies=config.max_plies,
            add_noise=False,
            temperature=0.0,
        )
        samples.extend(record.samples)

    if not samples:
        raise RuntimeError("没有收集到任何局面")
    return samples


def label_with_teacher(config: PretrainConfig, samples: list[Sample], teacher=None) -> list[Sample]:
    """把每个局面的 π 换成 v3 老师的 π。"""
    teacher = teacher or V3Teacher(
        budget_ms=config.teacher_budget_ms,
        max_depth=config.teacher_depth,
        top_k=config.teacher_top_k,
    )

    labeled: list[Sample] = []
    for sample in samples:
        pi = teacher.label(sample.position)
        labeled.append(Sample(
            position=sample.position,
            pi=tuple(pi),
            z=sample.z,
        ))
    return labeled


def tactical_snapshot(model: OzeanNet, simulations: int) -> dict:
    """训练前后各做一次战术题（裸 MCTS 和“带护栏”都记录）。"""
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


def run_pretrain(config: PretrainConfig, *, teacher=None, log=print) -> dict:
    """执行预训练，返回结果字典。"""
    _validate(config)
    started = time.perf_counter()

    run_dir = Path(config.output_dir) if config.output_dir else (
        ROOT / "runs" / "pretrain" / time.strftime("%Y-%m-%d-%H%M%S")
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    model = OzeanNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)

    # ① 收集局面（z 来自 v4 对局）
    raw_samples = collect_positions(config)
    if log:
        log(f"收集局面：{len(raw_samples)} 条")

    # ② 老师打标签
    teacher_started = time.perf_counter()
    samples = label_with_teacher(config, raw_samples, teacher=teacher)
    teacher_seconds = time.perf_counter() - teacher_started
    if log:
        log(f"老师标注：{len(samples)} 条，用时 {teacher_seconds:.1f}s")

    # ③ 训练前战术
    model.eval()
    before = tactical_snapshot(model, config.tactical_simulations)

    # ④ 监督训练
    history = train(
        model,
        optimizer,
        samples,
        epochs=config.epochs,
        batch_size=config.batch_size,
        rng=random.Random(config.seed),
        log=None,
    )

    # ⑤ 训练后战术
    model.eval()
    after = tactical_snapshot(model, config.tactical_simulations)

    # ⑥ 保存
    checkpoint_path = run_dir / "checkpoint.pt"
    weights_path = run_dir / "weights.pt"
    save_checkpoint(model, optimizer, checkpoint_path, extra={
        "config": asdict(config),
        "before": before,
        "after": after,
    })
    model.save(weights_path)

    elapsed = time.perf_counter() - started
    result = {
        "config": asdict(config),
        "samples": len(samples),
        "history": history,
        "before": before,
        "after": after,
        "run_dir": str(run_dir),
        "checkpoint": str(checkpoint_path),
        "weights": str(weights_path),
        "seconds": round(elapsed, 1),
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
        log(f"战术：{before} → {after}")
        log(f"产物：{run_dir}")
        log(f"用时：{elapsed:.1f}s")

    return result
