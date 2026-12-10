"""S20.2b 的测试：权重、打分、选点、存取与"身份证"校验。"""

import json
import shutil
import uuid
from pathlib import Path

import pytest

from gomoku_v2.features import FEATURE_SIZE, BLACK, EMPTY, WHITE, move_features
from gomoku_v2.features import PATTERNS
from gomoku_v2.rl.linear.model import (
    DEFAULT_WEIGHTS,
    FEATURE_NAME,
    FORMAT_VERSION,
    NORMALIZER,
    LinearModel,
)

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


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


def test_default_weights_are_the_hand_tuned_ones():
    model = LinearModel()

    assert model.weights == tuple(float(w) for w in DEFAULT_WEIGHTS)


def test_wrong_length_is_rejected():
    with pytest.raises(ValueError):
        LinearModel([1.0, 2.0])


def test_score_is_the_normalised_dot_product_of_weights_and_features():
    board = empty_board()
    board[7][7] = BLACK
    weights = [float(i) for i in range(FEATURE_SIZE)]
    model = LinearModel(weights)

    raw = sum(w * f for w, f in zip(model.weights, move_features(board, (7, 8), BLACK)))

    assert model.score(board, (7, 8), BLACK) == raw / NORMALIZER


def test_score_grows_when_the_move_extends_a_three():
    board = empty_board()
    for col in (5, 6, 7):
        board[7][col] = BLACK
    model = LinearModel()

    strong = model.score(board, (7, 8), BLACK)     # 接到三连上，造出"四"的窗口
    weak = model.score(board, (0, 0), BLACK)       # 角落

    assert strong > weak


def test_best_move_picks_the_highest_scoring_candidate():
    board = empty_board()
    for col in (5, 6, 7):
        board[7][col] = BLACK
    model = LinearModel()

    move = model.best_move(board, BLACK, [(0, 0), (7, 8), (7, 4)])

    assert move == (7, 8)


def test_best_move_rejects_empty_candidates():
    with pytest.raises(ValueError):
        LinearModel().best_move(empty_board(), BLACK, [])


def test_save_and_load_round_trip(work_dir):
    model = LinearModel([float(i) for i in range(FEATURE_SIZE)])
    path = work_dir / "weights.json"

    model.save(path, meta={"games": 10})
    loaded = LinearModel.load(path)

    assert loaded.weights == model.weights
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["format"] == FORMAT_VERSION
    assert raw["feature"] == FEATURE_NAME
    assert raw["meta"] == {"games": 10}


def test_load_rejects_wrong_format_or_feature(work_dir):
    path = work_dir / "weights.json"
    LinearModel().save(path)

    data = json.loads(path.read_text(encoding="utf-8"))
    data["format"] = 99
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        LinearModel.load(path)

    data["format"] = FORMAT_VERSION
    data["feature"] = "something-else"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        LinearModel.load(path)
