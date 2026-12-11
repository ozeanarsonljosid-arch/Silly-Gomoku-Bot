"""完整实验：自博弈 → ReplayBuffer → 训练 → 评估 → checkpoint。

P7 把前面各部分串成一条可运行的流水线：

  ① 用当前网络 + MCTS 自博弈 K 局；
  ② 把每局的 Sample 放进 ReplayBuffer；
  ③ 从 Buffer 训练若干 epoch；
  ④ 训练前/后各对随机玩家评估一次；
  ⑤ 保存 checkpoint（模型 + 优化器）和推理权重；
  ⑥ 把配置、训练曲线、评估结果写进 runs/experiments/<时间戳>/。

注意：
  · 这是“一轮”实验，不是完整 AlphaZero 的无限迭代；
  · 自博弈/评估都只用 CPU 小规模，重点是流程可复现；
  · “训练后一定更强”不是必然，结果要如实记录。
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
from ozean_v4.selfplay import play_game
from ozean_v4.train.buffer import ReplayBuffer
from ozean_v4.train.loop import save_checkpoint, train

# v4/ 根目录：src/ozean_v4/train/experiment.py → 上溯 4 层
ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class ExperimentConfig:
    """一次实验的全部参数。

    字段：
      selfplay_games       : 自博弈多少局；
      selfplay_simulations : 自博弈每步 MCTS 模拟次数；
      train_epochs         : 在 Buffer 上训练多少轮；
      batch_size           : 训练 batch 大小；
      eval_games           : 训练前/后各评估多少局；
      eval_simulations     : 评估时每步 MCTS 模拟次数；
      max_plies            : 自博弈每局最多手数；
      eval_max_plies       : 评估每局最多手数；
      learning_rate        : Adam 学习率；
      seed                 : 随机种子；
      output_dir           : 产物目录；None 时自动生成 runs/experiments/<时间戳>。
    """

    selfplay_games: int = 5
    selfplay_simulations: int = 10
    train_epochs: int = 3
    batch_size: int = 8
    eval_games: int = 4
    eval_simulations: int = 10
    max_plies: int = 225
    eval_max_plies: int = 225
    learning_rate: float = 1e-3
    seed: int = 0
    output_dir: str | None = None


def _validate(config: ExperimentConfig) -> None:
    """检查明显不合法的参数，尽早失败。"""
    if config.selfplay_games < 1:
        raise ValueError("selfplay_games 必须 >= 1")
    if config.selfplay_simulations < 1:
        raise ValueError("selfplay_simulations 必须 >= 1")
    if config.train_epochs < 1:
        raise ValueError("train_epochs 必须 >= 1")
    if config.batch_size < 1:
        raise ValueError("batch_size 必须 >= 1")
    if config.eval_games < 1:
        raise ValueError("eval_games 必须 >= 1")
    if config.max_plies < 1 or config.eval_max_plies < 1:
        raise ValueError("max_plies / eval_max_plies 必须 >= 1")


def run_experiment(config: ExperimentConfig, *, log=print) -> dict:
    """执行一次完整实验，返回可 JSON 序列化的结果字典。"""
    _validate(config)
    started = time.perf_counter()

    # 目录：所有产物放一起，方便事后看。
    run_dir = Path(config.output_dir) if config.output_dir else (
        ROOT / "runs" / "experiments" / time.strftime("%Y-%m-%d-%H%M%S")
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    # 固定种子：模型初始化、自博弈、评估都可复现。
    seed = config.seed
    model = OzeanNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate)
    evaluator = NetEvaluator(model)

    # ── ① 训练前评估 ───────────────────────────────────────────
    # 用同一个 evaluator；评估时 MCTS 不探索，温度 0。
    model.eval()
    before_player = MCTSPlayer(
        evaluator,
        simulations=config.eval_simulations,
        rng=random.Random(seed + 1),
    )
    before = evaluate(
        before_player,
        RandomPlayer(rng=random.Random(seed + 2)),
        games=config.eval_games,
        max_plies=config.eval_max_plies,
    )
    if log:
        log(f"训练前：{before.wins} 胜 / {before.losses} 负 / {before.draws} 和 "
            f"/ {before.unfinished} 未完成")

    # ── ② 自博弈，填 Buffer ────────────────────────────────────
    buffer = ReplayBuffer(capacity=max(1000, config.selfplay_games * config.max_plies))
    finished_games = 0
    sample_count = 0

    for game_index in range(config.selfplay_games):
        model.eval()   # 搜索/推理模式
        black = MCTSPlayer(
            evaluator,
            simulations=config.selfplay_simulations,
            add_noise=True,
            temperature=1.0,
            rng=random.Random(seed + 10 + game_index * 2),
        )
        white = MCTSPlayer(
            evaluator,
            simulations=config.selfplay_simulations,
            add_noise=True,
            temperature=1.0,
            rng=random.Random(seed + 11 + game_index * 2),
        )

        record = play_game(
            black,
            white,
            max_plies=config.max_plies,
            add_noise=True,
            temperature=1.0,
        )
        buffer.add(record.samples)
        sample_count += len(record.samples)
        if record.finished:
            finished_games += 1

        if log:
            log(f"自博弈 {game_index + 1}/{config.selfplay_games}："
                f"{record.plies} 手，finished={record.finished}，"
                f"samples={len(record.samples)}")

    if len(buffer) == 0:
        raise RuntimeError("Buffer 为空：自博弈没有产生样本")

    # ── ③ 训练 ─────────────────────────────────────────────────
    history = train(
        model,
        optimizer,
        list(buffer.samples),
        epochs=config.train_epochs,
        batch_size=config.batch_size,
        rng=random.Random(seed + 100),
        log=log,
    )

    # ── ④ 训练后评估 ───────────────────────────────────────────
    model.eval()
    after_player = MCTSPlayer(
        evaluator,
        simulations=config.eval_simulations,
        rng=random.Random(seed + 1),       # 与训练前用同一个种子，公平对比
    )
    after = evaluate(
        after_player,
        RandomPlayer(rng=random.Random(seed + 2)),
        games=config.eval_games,
        max_plies=config.eval_max_plies,
    )
    if log:
        log(f"训练后：{after.wins} 胜 / {after.losses} 负 / {after.draws} 和 "
            f"/ {after.unfinished} 未完成")

    # ── ⑤ 保存产物 ─────────────────────────────────────────────
    checkpoint_path = run_dir / "checkpoint.pt"
    weights_path = run_dir / "weights.pt"
    save_checkpoint(model, optimizer, checkpoint_path, extra={
        "config": asdict(config),
        "before": asdict(before),
        "after": asdict(after),
    })
    model.save(weights_path)

    elapsed = time.perf_counter() - started
    result = {
        "config": asdict(config),
        "selfplay_games": config.selfplay_games,
        "finished_games": finished_games,
        "samples": sample_count,
        "training_history": history,
        "before": asdict(before),
        "after": asdict(after),
        "run_dir": str(run_dir),
        "checkpoint": str(checkpoint_path),
        "weights": str(weights_path),
        "seconds": round(elapsed, 1),
    }

    # 配置、训练曲线、总结果各写一份 JSON，方便实验记录引用。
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
        log(f"产物：{run_dir}")
        log(f"用时：{elapsed:.1f} 秒")

    return result
