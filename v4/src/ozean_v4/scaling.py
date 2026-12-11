"""搜索预算 scaling：固定模型，改变每步 MCTS 模拟数，看战术通过率。

这不是完整的 training scaling law：
  · 模型不变；
  · 只改变“每步愿意花多少次模拟”；
  · 测量战术题通过率和每步耗时。

为什么先做这个：
  它便宜，可以快速判断“加模拟数到底有没有用”；
  如果 10 → 300 的战术曲线完全不动，
  那么花几小时训练更多数据也可能是白费。

正式训练 scaling 需要每组重新自博弈/训练，成本高得多。
"""

from __future__ import annotations

import json
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from ozean_v4 import settings
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet
from ozean_v4.players import MCTSPlayer
from ozean_v4.tactics import build_cases, evaluate_tactics

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class SearchScalingConfig:
    """搜索预算扫描的配置。

    simulations : 要测试的每步模拟数列表；
    weights_path: 固定模型权重；None 时用 settings.resolve_weights()；
    seed        : 随机种子；
    output_dir  : 结果目录；None 时自动生成。
    """

    simulations: tuple[int, ...] = (10, 50, 100, 300)
    weights_path: str | None = None
    seed: int = 0
    output_dir: str | None = None


def run_search_scaling(config: SearchScalingConfig, *, log=print) -> dict:
    """对每个模拟数跑一遍固定战术题，返回结果并写 JSON。"""
    if not config.simulations:
        raise ValueError("simulations 不能为空")
    if any(value < 1 for value in config.simulations):
        raise ValueError("simulations 必须 >= 1")

    run_dir = Path(config.output_dir) if config.output_dir else (
        ROOT / "runs" / "scaling" / time.strftime("%Y-%m-%d-%H%M%S")
    )
    run_dir.mkdir(parents=True, exist_ok=True)

    if config.weights_path:
        weights_path = Path(config.weights_path)
        model = OzeanNet.load(weights_path)
    else:
        latest = settings.resolve_weights()
        weights_path = latest
        model = OzeanNet.load(latest) if latest else OzeanNet()

    evaluator = NetEvaluator(model)
    cases = build_cases()
    results = []

    for simulations in config.simulations:
        player = MCTSPlayer(
            evaluator,
            simulations=simulations,
            use_guard=False,          # 测“纯搜索”的 scaling，不戴护栏
            rng=random.Random(config.seed + simulations),
        )
        started = time.perf_counter()
        tactics = evaluate_tactics(player, cases)
        elapsed = time.perf_counter() - started

        record = {
            "simulations": simulations,
            "pass_rate": tactics["pass_rate"],
            "passed": tactics["passed"],
            "total": tactics["total"],
            "by_category": tactics["by_category"],
            "seconds": round(elapsed, 3),
            "ms_per_move": round(elapsed / len(cases) * 1000, 1),
        }
        results.append(record)

        if log:
            log(
                f"sims={simulations:>4}  "
                f"pass={tactics['passed']}/{tactics['total']}  "
                f"{record['ms_per_move']:.1f} ms/move"
            )

    payload = {
        "config": asdict(config),
        "weights": str(weights_path) if weights_path else None,
        "results": results,
    }
    (run_dir / "search_scaling.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if log:
        log(f"产物：{run_dir}")
    return payload


def summarize(payload: dict) -> str:
    """把结果整理成一段可复制的文字表。"""
    lines = []
    for row in payload["results"]:
        lines.append(
            f"{row['simulations']:>4} 模拟  "
            f"{row['passed']}/{row['total']}  "
            f"{row['pass_rate']:.1%}  "
            f"{row['ms_per_move']:.1f} ms/步"
        )
    return "\n".join(lines)
