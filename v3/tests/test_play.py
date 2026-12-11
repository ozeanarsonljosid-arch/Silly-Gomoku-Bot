"""play.py 的测试：一局结束、记录字段、多局统计、落盘。"""

import random
import shutil
import uuid
from pathlib import Path

from gomoku3.models.linear.model import LinearModel
from gomoku3.play import play_match, play_one, save_records
from gomoku3.players.agent import Agent
from gomoku3.players.random import RandomPlayer


TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def test_random_vs_random_finishes_and_records():
    record = play_one(RandomPlayer(random.Random(1)), RandomPlayer(random.Random(2)))
    assert record.plies > 0
    assert record.result in {"black_win", "white_win", "draw", "max_plies"}
    assert len(record.moves) == record.plies
    assert record.timed_out is None


def test_match_counts_add_up():
    summary = play_match(RandomPlayer(random.Random(1)), RandomPlayer(random.Random(2)),
                         games=4, opening_random=True, rng=random.Random(5))
    assert summary["games"] == 4
    assert summary["wins"] + summary["losses"] + summary["draws"] == 4


def test_save_records_writes_jsonl():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    try:
        record = play_one(RandomPlayer(random.Random(1)), RandomPlayer(random.Random(2)))
        target = save_records([record], run_dir)
        lines = target.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 1
        assert "result" in lines[0]
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
