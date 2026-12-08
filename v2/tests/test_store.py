"""S8 的测试：目录创建、写入行数、每行可解析、追加不覆盖。

注意：不用 pytest 的 tmp_path —— 当前沙箱不允许在系统临时目录下建目录，
所以测试自己造一个仓库内的临时目录，用完删掉。
"""

import json
import shutil
import uuid
from pathlib import Path

import pytest

from gomoku_v2.arena.play import run
from gomoku_v2.arena.store import load, new_run_dir, save
from gomoku_v2.bots.random_player import RandomPlayer

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


@pytest.fixture()
def work_dir():
    path = TEST_RUNS / uuid.uuid4().hex
    path.mkdir(parents=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)
    try:
        TEST_RUNS.rmdir()          # 父目录空了就一起删，避免 runs/_test 残留
    except OSError:
        pass


def make_records(count: int):
    return [
        run(RandomPlayer(seed=i * 2), RandomPlayer(seed=i * 2 + 1))
        for i in range(count)
    ]


def test_new_run_dir_creates_a_timestamped_folder(work_dir):
    path = new_run_dir(work_dir)

    assert path.is_dir()
    assert path.parent == work_dir
    assert len(path.name) == 17          # 2026-12-08-193005


def test_save_writes_one_line_per_record(work_dir):
    target = save(make_records(3), new_run_dir(work_dir))

    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    for line in lines:
        data = json.loads(line)
        assert data["result"] in {"black_win", "white_win", "draw", "max_plies"}


def test_save_appends_and_load_round_trips(work_dir):
    run_dir = new_run_dir(work_dir)
    save(make_records(2), run_dir)
    save(make_records(1), run_dir)

    data = load(run_dir)

    assert len(data) == 3
    assert all("moves" in item and "plies" in item for item in data)


def test_load_missing_file_returns_empty(work_dir):
    assert load(work_dir / "nope") == []
