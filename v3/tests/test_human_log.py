"""human_log.py 的测试：一步一条、错误一条、路径按日期分目录。"""

import json
import shutil
import uuid
from pathlib import Path

from gomoku3 import human_log

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def work_dir():
    path = TEST_RUNS / uuid.uuid4().hex
    path.mkdir(parents=True)
    return path


def test_log_step_writes_one_jsonl_line():
    directory = work_dir()
    try:
        board = [[0] * 15 for _ in range(15)]
        path = human_log.log_step("game-1", "linear-v3-default", [7, 7], [8, 8],
                                  board, 1, "playing", log_dir=directory)
        lines = path.read_text(encoding="utf-8").strip().splitlines()
        record = json.loads(lines[0])
        assert record["game_id"] == "game-1"
        assert record["human"] == [7, 7]
        assert record["bot"] == [8, 8]
        assert record["status"] == "playing"
        assert path.parent.name  # 日期目录
    finally:
        shutil.rmtree(directory, ignore_errors=True)


def test_log_error_writes_errors_file():
    directory = work_dir()
    try:
        path = human_log.log_error("game-2", "boom", {"move": [0, 0]}, log_dir=directory)
        assert path.name == "errors.jsonl"
        record = json.loads(path.read_text(encoding="utf-8").strip())
        assert record["error"] == "boom"
    finally:
        shutil.rmtree(directory, ignore_errors=True)
