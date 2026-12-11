"""human_log.py —— 人机对局记录（给排查“诡异局面”用）。

唯一职责：把网页上的每一步落子写到 runs/human_games/ 下。
不参与规则、不参与搜索；出错也不影响对局。
"""

import json
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = ROOT / "runs" / "human_games"


def new_game_id() -> str:
    """一局一个 id：时间戳 + 短随机。"""
    return time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]


def _append(path: Path, record: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path


def log_step(game_id: str, model_id: str, human_move, bot_move, board,
             turn: int, status: str, log_dir: Path | None = None) -> Path:
    """记录一步：你下哪、电脑下哪、之后棋盘什么样。"""
    day = time.strftime("%Y-%m-%d")
    directory = Path(log_dir) if log_dir is not None else LOG_DIR
    path = directory / day / f"{game_id}.jsonl"
    return _append(path, {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "game_id": game_id,
        "model": model_id,
        "human": list(human_move) if human_move is not None else None,
        "bot": list(bot_move) if bot_move is not None else None,
        "turn": turn,
        "status": status,
        "board": board,
    })


def log_error(game_id: str, message: str, body: dict, log_dir: Path | None = None) -> Path:
    """记录一次失败请求（比如引擎异常），方便复现。"""
    day = time.strftime("%Y-%m-%d")
    directory = Path(log_dir) if log_dir is not None else LOG_DIR
    path = directory / day / "errors.jsonl"
    return _append(path, {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "game_id": game_id,
        "error": message,
        "body": body,
    })
