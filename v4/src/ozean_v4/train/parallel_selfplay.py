"""并行自博弈：多个子进程各自下棋，父进程合并样本。

为什么不用 multiprocessing：
  Windows 下 ProcessPool 依赖命名管道；
  某些受限环境会拒绝访问。
这里改用 subprocess + 临时 pickle 文件：
  · 每个 worker 一个进程；
  · 每个 worker 写自己的样本文件；
  · 父进程等待后合并。

注意：
  · 每个 worker 只用自己的 CPU 线程（torch 设 1）；
  · 每个 worker 从同一份权重文件加载模型；
  · 不共享搜索树，避免锁竞争。
"""

from __future__ import annotations

import os
import pickle
import random
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import load_model
from ozean_v4.players import MCTSPlayer
from ozean_v4.selfplay import Sample, play_game

ROOT = Path(__file__).resolve().parents[3]     # v4/


@dataclass(frozen=True)
class SelfPlayTask:
    weights_path: str
    games: int
    simulations: int
    max_plies: int
    seed: int
    use_guard: bool = True
    add_noise: bool = True
    temperature: float = 1.0


def _play_games(task: SelfPlayTask) -> list[Sample]:
    """一个 worker 实际执行：加载模型，下 task.games 局。"""
    import torch

    # 防止 8 个 worker 各自开 16 个线程，导致 128 线程互相抢。
    torch.set_num_threads(1)

    model = load_model(task.weights_path)
    evaluator = NetEvaluator(model)
    samples: list[Sample] = []

    for index in range(task.games):
        black = MCTSPlayer(
            evaluator,
            simulations=task.simulations,
            add_noise=task.add_noise,
            temperature=task.temperature,
            use_guard=task.use_guard,
            rng=random.Random(task.seed + index * 2),
        )
        white = MCTSPlayer(
            evaluator,
            simulations=task.simulations,
            add_noise=task.add_noise,
            temperature=task.temperature,
            use_guard=task.use_guard,
            rng=random.Random(task.seed + index * 2 + 1),
        )
        record = play_game(
            black,
            white,
            max_plies=task.max_plies,
            add_noise=task.add_noise,
            temperature=task.temperature,
        )
        samples.extend(record.samples)

    return samples


def _start_subprocess_worker(task: SelfPlayTask) -> subprocess.Popen:
    command = [
        sys.executable,
        "-m",
        "ozean_v4.train.selfplay_worker",
        "--weights", task.weights_path,
        "--games", str(task.games),
        "--simulations", str(task.simulations),
        "--max-plies", str(task.max_plies),
        "--seed", str(task.seed),
    ]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + (
        ";" + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    return subprocess.Popen(
        command,
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def run_parallel_selfplay(
    *,
    weights_path: str | Path,
    total_games: int,
    workers: int,
    simulations: int,
    max_plies: int,
    seed: int,
    use_guard: bool = True,
    add_noise: bool = True,
    temperature: float = 1.0,
) -> list[Sample]:
    """把 total_games 分给 workers 个进程，合并返回样本。"""
    if total_games < 1:
        raise ValueError("total_games 必须 >= 1")
    if workers < 1:
        raise ValueError("workers 必须 >= 1")

    weights_path = str(Path(weights_path))
    worker_count = min(workers, total_games)
    base = total_games // worker_count
    remainder = total_games % worker_count

    tasks = []
    for index in range(worker_count):
        games = base + (1 if index < remainder else 0)
        tasks.append(SelfPlayTask(
            weights_path=weights_path,
            games=games,
            simulations=simulations,
            max_plies=max_plies,
            seed=seed + index * 10_000,
            use_guard=use_guard,
            add_noise=add_noise,
            temperature=temperature,
        ))

    if worker_count == 1:
        return _play_games(tasks[0])

    processes = [
        _start_subprocess_worker(task)
        for task in tasks
    ]

    samples: list[Sample] = []
    for index, process in enumerate(processes):
        stdout, stderr = process.communicate()
        if process.returncode != 0:
            detail = stderr.decode("utf-8", errors="replace")[-2000:]
            raise RuntimeError(
                f"selfplay worker {index} 退出码 {process.returncode}: {detail}"
            )
        samples.extend(pickle.loads(stdout))
    return samples
