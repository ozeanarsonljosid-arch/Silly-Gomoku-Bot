"""train/linear.py 的测试：退火、更新方向、短训练产物。"""

import json
import shutil
import uuid
from pathlib import Path

import pytest

from gomoku3.env.board import BLACK, EMPTY, new_game, play
from gomoku3.models.linear.model import LinearModel, NORMALIZER
from gomoku3.models.linear import features
from gomoku3.train.linear import epsilon_at, train, update

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def test_epsilon_anneals_and_has_a_floor():
    assert epsilon_at(0) == pytest.approx(0.2)
    assert epsilon_at(100) < epsilon_at(0)
    assert epsilon_at(10000) == pytest.approx(0.01)


def test_update_moves_weights_toward_the_target():
    model = LinearModel([0.0] * 64)
    position = play(new_game(), (7, 7))
    board = position.board
    move = (7, 8)
    player = BLACK
    features_vector = features.move_features(board, move, player)

    error = update(model, board, move, player, target=1.0, alpha=0.01)

    assert error == pytest.approx(1.0)
    changed = [w for w in model.weights if w != 0]
    assert changed
    assert all(abs(w) < 1.0 for w in model.weights)      # 梯度归一化后步长很小
    assert all(w >= 0 for w, f in zip(model.weights, features_vector) if f)


def test_short_training_writes_its_artifacts():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    try:
        result = train(games=4, seed=1, snapshot_every=2, eval_games=2,
                       accept_games=2, out_dir=run_dir, log=lambda *_: None)
        assert Path(result["run_dir"]).is_dir()
        assert (run_dir / "config.json").is_file()
        assert (run_dir / "final.json").is_file()
        config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        assert config["games_requested"] == 4
        assert result["history"]
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
