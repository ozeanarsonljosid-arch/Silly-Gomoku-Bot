"""一局的结果。"""

import json
from dataclasses import asdict, dataclass


@dataclass
class Record:
    """一局棋的流水账。"""

    black: str
    white: str
    moves: list
    result: str          # black_win / white_win / draw / max_plies
    plies: int
    seconds: float

    def to_jsonl(self) -> str:
        """一行 JSON（便于追加到 runs/games.jsonl）。"""
        return json.dumps(asdict(self), ensure_ascii=False)
