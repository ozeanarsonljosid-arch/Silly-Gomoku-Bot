"""S19.1 的测试：训练能存盘、能读回、元信息齐全。"""

import json
import shutil
import uuid
from pathlib import Path

import pytest

from gomoku_v2.rl.tabular.training import load_run, new_run_dir, train_and_save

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


def test_train_and_save_writes_both_files(work_dir):
    meta = train_and_save(games=10, seed=1, run_dir=work_dir)

    assert (work_dir / "qtable.json").is_file()
    assert (work_dir / "meta.json").is_file()
    assert meta["games"] == 10
    assert meta["table_size"] > 0
    assert set(meta["wins"]) == {"1", "2", "None"}


def test_load_run_round_trips_the_table(work_dir):
    meta = train_and_save(games=10, seed=2, run_dir=work_dir)
    table, loaded = load_run(work_dir)

    assert len(table) == meta["table_size"]
    assert loaded["seed"] == 2
    assert all(isinstance(v, float) for v in table.to_dict().values())


def test_meta_json_is_readable(work_dir):
    train_and_save(games=5, seed=3, run_dir=work_dir)

    raw = json.loads((work_dir / "meta.json").read_text(encoding="utf-8"))

    assert raw["epsilon"] == 0.2
    assert "created" in raw


def test_new_run_dir_uses_a_timestamp(work_dir):
    path = new_run_dir(work_dir)

    assert path.parent == work_dir
    assert len(path.name) == 17
