"""把对局记录写进 runs/product/<时间戳>/games.jsonl。

设计：一次运行一个目录，方便"同一批实验"放在一起；
文件用追加模式，跑第二次不会覆盖第一次。
"""

import json
from datetime import datetime
from pathlib import Path

# v2/src/gomoku_v2/arena/store.py → 上四级就是 v2/，产品产物放 runs/product
DEFAULT_RUNS = Path(__file__).resolve().parents[3] / "runs" / "product"


def new_run_dir(runs_dir: Path | str = DEFAULT_RUNS) -> Path:
    """按当前时间建一个运行目录，已存在就复用。"""
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    path = Path(runs_dir) / stamp
    path.mkdir(parents=True, exist_ok=True)
    return path


def save(records, run_dir: Path | str) -> Path:
    """把一批 Record 追加写进 <run_dir>/games.jsonl，返回文件路径。"""
    target = Path(run_dir) / "games.jsonl"
    with target.open("a", encoding="utf-8") as handle:
        for record in records:
            handle.write(record.to_jsonl() + "\n")
    return target


def load(run_dir: Path | str) -> list[dict]:
    """读回一批记录（每行一个字典）。"""
    target = Path(run_dir) / "games.jsonl"
    if not target.is_file():
        return []
    return [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines() if line]
