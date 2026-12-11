"""完整实验测试：小规模跑通自博弈 → 训练 → 评估 → checkpoint。"""

import shutil
import uuid

import torch
from pathlib import Path

from ozean_v4.net.model import OzeanNet
from ozean_v4.train.experiment import ExperimentConfig, run_experiment
from ozean_v4.train.loop import load_checkpoint

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def test_small_experiment_end_to_end():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    config = ExperimentConfig(
        selfplay_games=1,
        selfplay_simulations=2,
        train_epochs=1,
        batch_size=2,
        eval_games=1,
        eval_simulations=1,
        max_plies=4,
        eval_max_plies=4,
        seed=0,
        output_dir=str(run_dir),
    )
    try:
        result = run_experiment(config, log=None)

        assert result["samples"] >= 1
        assert result["before"]["games"] == 1
        assert result["after"]["games"] == 1
        assert result["training_history"]

        assert (run_dir / "config.json").is_file()
        assert (run_dir / "history.json").is_file()
        assert (run_dir / "summary.json").is_file()
        assert (run_dir / "checkpoint.pt").is_file()
        assert (run_dir / "weights.pt").is_file()

        weights = OzeanNet.load(run_dir / "weights.pt")
        model = OzeanNet()
        optimizer = torch.optim.Adam(model.parameters())
        extra = load_checkpoint(model, optimizer, run_dir / "checkpoint.pt")
        assert "before" in extra
        assert "after" in extra
        assert len(weights.state_dict()) == len(model.state_dict())
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
