"""训练一批局，并把 Q 表与元信息存到 runs/rl/tabular/<时间戳>/。

为什么单独存盘：S19.2 要用"训练前 vs 训练后"的同一份参数去对局，
不存下来就只能重训，实验没法对比。
"""

import json
import random
from datetime import datetime
from pathlib import Path

from gomoku_v2.rl.tabular.mc import train
from gomoku_v2.rl.tabular.qtable import QTable

# src/gomoku_v2/rl/tabular/training.py → 上四级是 v2/
RUNS = Path(__file__).resolve().parents[4] / "runs" / "rl" / "tabular"


def new_run_dir(runs_dir: Path | str = RUNS) -> Path:
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    path = Path(runs_dir) / stamp
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_run(table: QTable, meta: dict, run_dir: Path | str | None = None) -> Path:
    """存 qtable.json + meta.json，返回这次运行的目录。"""
    target = Path(run_dir) if run_dir else new_run_dir()
    target.mkdir(parents=True, exist_ok=True)
    (target / "qtable.json").write_text(
        json.dumps(table.to_dict(), ensure_ascii=False, indent=0), encoding="utf-8")
    (target / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def load_run(run_dir: Path | str) -> tuple[QTable, dict]:
    """读回一次训练的参数与元信息。"""
    target = Path(run_dir)
    table = QTable.from_dict(json.loads((target / "qtable.json").read_text(encoding="utf-8")))
    meta = json.loads((target / "meta.json").read_text(encoding="utf-8"))
    return table, meta


def train_and_save(games: int = 10000, epsilon: float = 0.2, seed: int = 42,
                   run_dir: Path | str | None = None) -> dict:
    """跑 games 局、存盘、返回一份小结。"""
    table = QTable()
    result = train(table, random.Random(seed), games=games, epsilon=epsilon)

    meta = {
        "games": games,
        "epsilon": epsilon,
        "seed": seed,
        "table_size": result["table_size"],
        "wins": {str(k): v for k, v in result["wins"].items()},
        "steps": result["stats"].steps,
        "explored": result["stats"].explored,
        "ratio": round(result["stats"].ratio(), 4),
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    target = save_run(table, meta, run_dir)
    meta["run_dir"] = str(target)
    return meta
