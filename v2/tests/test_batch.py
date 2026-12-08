"""S10 的测试：批量入口能跑、能落盘、能返回状态码。"""

import shutil
import uuid
from pathlib import Path

import pytest

from gomoku_v2.arena.batch import main, play_many

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


@pytest.fixture()
def work_dir():
    path = TEST_RUNS / uuid.uuid4().hex
    path.mkdir(parents=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)
    try:
        TEST_RUNS.rmdir()
    except OSError:
        pass


def test_play_many_returns_one_record_per_game():
    records, errors = play_many(5)

    assert len(records) == 5
    assert errors == []
    assert all(record.plies > 0 for record in records)


def test_main_writes_a_run_and_returns_zero(work_dir, capsys):
    code = main(games=5, runs_dir=work_dir)

    assert code == 0
    folders = [p for p in work_dir.iterdir() if p.is_dir()]
    assert len(folders) == 1
    target = folders[0] / "games.jsonl"
    assert len(target.read_text(encoding="utf-8").splitlines()) == 5

    out = capsys.readouterr().out
    assert "跑了 5 局" in out
    assert "棋谱写入" in out
