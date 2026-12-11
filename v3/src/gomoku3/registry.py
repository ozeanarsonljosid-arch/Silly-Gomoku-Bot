"""registry.py —— 模型 / 玩家登记处。

唯一职责：id → "怎么造一个 Player"。
API 的 GET /v1/models 读的就是 data/models/ 下的 manifest。
"""

import json
import random
from pathlib import Path

from gomoku3.models.linear.model import LinearModel
from gomoku3.players.agent import Agent
from gomoku3.players.random import RandomPlayer

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "models"

DEFAULTS = {
    "linear": {"strategy": "search", "budget_ms": 2000, "max_depth": 6},
    "random": {"strategy": "uniform"},
}


def _manifest(model_id: str):
    path = DATA_DIR / model_id / "manifest.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("id", model_id)
    return data


def list_models() -> list[dict]:
    """列出 data/models/ 下的全部模型（按 id 排序）。"""
    result = []
    if not DATA_DIR.is_dir():
        return result
    for entry in sorted(DATA_DIR.iterdir()):
        if not entry.is_dir():
            continue
        manifest = _manifest(entry.name)
        if manifest is None:
            continue
        entry = {
            "id": manifest["id"],
            "kind": manifest.get("kind", "linear"),
            "feature": manifest.get("feature"),
            "eval": manifest.get("eval"),
        }
        if entry["kind"] == "linear":
            defaults = DEFAULTS["linear"]
            entry.update({
                "strategy": manifest.get("strategy", defaults["strategy"]),
                "budget_ms": manifest.get("budget_ms", defaults["budget_ms"]),
                "max_depth": manifest.get("max_depth", defaults["max_depth"]),
                "sample_search": manifest.get("sample_search", False),
            })
        result.append(entry)
    # 随机玩家不是"模型"，但 API 层把它当成可调用的玩家
    result.append({"id": "random", "kind": "random", "feature": None, "eval": None})
    return result


def build_player(model_id: str, *, rng=None, strategy: str | None = None):
    """按 id 造一个 Player；id 不认识返回 None。"""
    if model_id == "random":
        return RandomPlayer(rng=rng if rng is not None else random.Random())

    manifest = _manifest(model_id)
    if manifest is None:
        return None

    kind = manifest.get("kind", "linear")
    if kind != "linear":
        return None

    defaults = DEFAULTS["linear"]
    weights = (DATA_DIR / model_id / manifest.get("weights", "weights.json"))
    model = LinearModel.load(weights)
    return Agent(
        model,
        strategy=strategy or manifest.get("strategy", defaults["strategy"]),
        budget_ms=manifest.get("budget_ms", defaults["budget_ms"]),
        max_depth=manifest.get("max_depth", defaults["max_depth"]),
        sample_search=manifest.get("sample_search", False),
        rng=rng,
    )
