"""Reference KL 与混合强化学习 smoke 测试。"""

import shutil
import uuid
from pathlib import Path

import numpy as np
import torch

from ozean_v4.net.model import OzeanNet
from ozean_v4.train.katago_rl import (
    KatagoRLConfig,
    policy_kl,
    run_katago_rl,
)

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def _make_npz(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    bits = np.zeros((1, 22, 232), dtype=np.uint8)
    bits[:, 0, :] = 1
    bits[0, 1, 7 * 15 + 7] = 1
    bits[0, 2, 7 * 15 + 8] = 1
    packed = np.packbits(bits, axis=2)
    policy = np.zeros((1, 2, 226), dtype=np.int16)
    policy[0, 0, 7 * 15 + 6] = 5
    targets = np.zeros((1, 64), dtype=np.float32)
    targets[0, :3] = (0.7, 0.2, 0.1)
    np.savez(
        path,
        binaryInputNCHWPacked=packed,
        globalInputNC=np.zeros((1, 39), dtype=np.float32),
        policyTargetsNCMove=policy,
        globalTargetsNC=targets,
        scoreDistrN=np.zeros((1, 570), dtype=np.int8),
        valueTargetsNCHW=np.zeros((1, 5, 15, 15), dtype=np.int8),
    )


def test_policy_kl_is_zero_for_same_weights():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    weights = run_dir / "weights.pt"
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        OzeanNet().save(weights)
        ref = OzeanNet.load(weights)
        student = OzeanNet.load(weights)
        states = torch.zeros(2, 3, 15, 15)
        legal = torch.ones(2, 225, dtype=torch.bool)

        value = policy_kl(ref, student, states, legal)

        assert abs(float(value.detach())) < 1e-6
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass


def test_katago_rl_smoke():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    data_dir = run_dir / "data"
    weights = run_dir / "ref.pt"
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        _make_npz(data_dir / "train" / "data0.npz")
        _make_npz(data_dir / "val" / "data0.npz")
        OzeanNet().save(weights)

        config = KatagoRLConfig(
            rounds=1,
            games_per_round=1,
            selfplay_simulations=1,
            max_plies=4,
            train_epochs=1,
            batch_size=2,
            learning_rate=1e-4,
            kl_beta=0.2,
            katago_fraction=0.5,
            katago_shards=1,
            katago_limit_per_shard=1,
            val_shards=1,
            tactical_simulations=1,
            seed=0,
            init_weights=str(weights),
            output_dir=str(run_dir / "run"),
        )
        result = run_katago_rl(config, data_dir=data_dir, log=None)

        assert result["history"]
        assert result["history"][0]["tactical"]["guard"]["total"] == 8
        assert (run_dir / "run" / "weights.pt").is_file()
        assert (run_dir / "run" / "summary.json").is_file()
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
