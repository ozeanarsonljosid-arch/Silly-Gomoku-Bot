"""迭代训练测试：参数变化、KL、快照恢复、小规模端到端。"""

import shutil
import uuid
from pathlib import Path

import torch

from ozean_v4.net.model import OzeanNet
from ozean_v4.train.iterative import (
    IterativeConfig,
    policy_kl,
    relative_weight_change,
    restore_weights,
    run_iterative_experiment,
    snapshot_weights,
)

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def test_relative_weight_change_is_zero_without_training():
    model = OzeanNet()
    before = snapshot_weights(model)

    relative, max_abs = relative_weight_change(model, before)

    assert relative == 0.0
    assert max_abs == 0.0


def test_relative_weight_change_detects_perturbation():
    model = OzeanNet()
    before = snapshot_weights(model)

    with torch.no_grad():
        next(model.parameters()).add_(0.01)

    relative, max_abs = relative_weight_change(model, before)

    assert relative > 0
    assert max_abs > 0


def test_snapshot_and_restore_roundtrip():
    model = OzeanNet()
    before = snapshot_weights(model)
    original = {name: parameter.detach().clone()
                for name, parameter in model.named_parameters()}

    with torch.no_grad():
        next(model.parameters()).add_(1.0)
    restore_weights(model, before)

    for name, parameter in model.named_parameters():
        assert torch.equal(parameter, original[name])


def test_policy_kl_is_zero_for_identical_distributions():
    probs = torch.tensor([[0.5, 0.5], [0.2, 0.8]])
    assert policy_kl(probs, probs) == 0.0


def test_policy_kl_is_positive_for_different_distributions():
    old = torch.tensor([[0.9, 0.1]])
    new = torch.tensor([[0.5, 0.5]])
    assert policy_kl(old, new) > 0


def test_small_iterative_experiment_end_to_end():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    config = IterativeConfig(
        rounds=2,
        games_per_round=1,
        selfplay_simulations=1,
        train_epochs=1,
        batch_size=2,
        validation_games=1,
        validation_simulations=1,
        eval_every_rounds=1,
        eval_games=1,
        eval_simulations=1,
        max_plies=4,
        eval_max_plies=4,
        patience=1,
        seed=0,
        output_dir=str(run_dir),
    )
    try:
        result = run_iterative_experiment(config, log=None)

        assert result["rounds_done"] >= 1
        assert result["history"]
        assert result["best_score_rate"] >= 0
        assert (run_dir / "checkpoint.pt").is_file()
        assert (run_dir / "weights.pt").is_file()
        assert (run_dir / "history.json").is_file()
        assert (run_dir / "summary.json").is_file()
        assert (run_dir / "config.json").is_file()

        first = result["history"][0]
        assert first["weight_relative"] >= 0
        assert first["weight_max_abs"] >= 0
        assert first["policy_kl"] >= 0
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass

def test_iterative_can_start_from_saved_weights():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    weights = run_dir / "init.pt"
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        OzeanNet().save(weights)

        config = IterativeConfig(
            rounds=1,
            games_per_round=1,
            selfplay_simulations=1,
            train_epochs=1,
            batch_size=1,
            validation_games=1,
            validation_simulations=1,
            eval_every_rounds=1,
            eval_games=1,
            eval_simulations=1,
            max_plies=2,
            eval_max_plies=2,
            patience=1,
            seed=0,
            init_weights=str(weights),
            output_dir=str(run_dir / "run"),
        )
        result = run_iterative_experiment(config, log=None)

        assert result["rounds_done"] == 1
        assert (run_dir / "run" / "weights.pt").is_file()
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass

