"""并行自博弈 smoke 测试。"""

import shutil
import uuid
from pathlib import Path

from ozean_v4.net.model import OzeanNet
from ozean_v4.train.parallel_selfplay import run_parallel_selfplay

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def test_parallel_selfplay_two_workers():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    weights = run_dir / "weights.pt"
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        OzeanNet().save(weights)

        samples = run_parallel_selfplay(
            weights_path=weights,
            total_games=2,
            workers=2,
            simulations=1,
            max_plies=4,
            seed=0,
        )

        assert samples
        assert len(samples) == 8
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
