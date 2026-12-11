"""KataGo 数据解析与预训练 smoke 测试。"""

import shutil
import uuid
from pathlib import Path

import numpy as np

from ozean_v4.data.katago import decode_arrays, load_shard
from ozean_v4.env.board import BLACK, WHITE
from ozean_v4.train.katago_pretrain import (
    KatagoPretrainConfig,
    run_katago_pretrain,
)

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def _make_npz(
    path: Path,
    *,
    own_stones,
    opp_stones,
    policy_weights,
    outcome,
) -> None:
    """构造一个合乎格式的迷你 shard（N=1）。"""
    path.parent.mkdir(parents=True, exist_ok=True)

    bits = np.zeros((1, 22, 232), dtype=np.uint8)
    bits[:, 0, :] = 1
    for row, col in own_stones:
        bits[0, 1, row * 15 + col] = 1
    for row, col in opp_stones:
        bits[0, 2, row * 15 + col] = 1
    packed = np.packbits(bits, axis=2)

    policy = np.zeros((1, 2, 226), dtype=np.int16)
    for move, weight in policy_weights.items():
        policy[0, 0, move[0] * 15 + move[1]] = weight

    targets = np.zeros((1, 64), dtype=np.float32)
    targets[0, :3] = outcome

    np.savez(
        path,
        binaryInputNCHWPacked=packed,
        globalInputNC=np.zeros((1, 39), dtype=np.float32),
        policyTargetsNCMove=policy,
        globalTargetsNC=targets,
        scoreDistrN=np.zeros((1, 570), dtype=np.int8),
        valueTargetsNCHW=np.zeros((1, 5, 15, 15), dtype=np.int8),
    )


def test_decode_black_to_move():
    own = [(7, 7)]
    opp = [(7, 8)]
    sample = decode_arrays(
        np.packbits(_one_record(own, opp), axis=1),
        _policy({(7, 6): 4, (8, 8): 1}),
        np.array([0.7, 0.2, 0.1], dtype=np.float32),
    )

    assert sample is not None
    assert sample.position.turn == BLACK
    assert sample.position.board[7][7] == BLACK
    assert sample.position.board[7][8] == WHITE
    assert sum(sample.pi) == 1.0
    assert sample.pi[7 * 15 + 6] > sample.pi[8 * 15 + 8]
    assert abs(sample.z - 0.5) < 1e-6


def test_decode_white_to_move():
    own = [(7, 7), (8, 8)]
    opp = [(7, 8), (8, 9), (9, 9)]
    sample = decode_arrays(
        np.packbits(_one_record(own, opp), axis=1),
        _policy({(7, 6): 1}),
        np.array([0.2, 0.7, 0.1], dtype=np.float32),
    )

    assert sample is not None
    assert sample.position.turn == WHITE
    assert sample.position.board[7][7] == WHITE
    assert sample.position.board[7][8] == BLACK
    assert abs(sample.z + 0.5) < 1e-6


def _one_record(own, opp):
    bits = np.zeros((22, 232), dtype=np.uint8)
    bits[0, :] = 1
    for row, col in own:
        bits[1, row * 15 + col] = 1
    for row, col in opp:
        bits[2, row * 15 + col] = 1
    return bits


def _policy(weights):
    policy = np.zeros(226, dtype=np.int16)
    for move, weight in weights.items():
        policy[move[0] * 15 + move[1]] = weight
    return policy


def test_load_shard_and_pretrain_smoke():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    train_path = run_dir / "data" / "train" / "data0.npz"
    val_path = run_dir / "data" / "val" / "data0.npz"
    try:
        _make_npz(
            train_path,
            own_stones=[(7, 7)],
            opp_stones=[(7, 8)],
            policy_weights={(7, 6): 4, (8, 8): 1},
            outcome=(0.7, 0.2, 0.1),
        )
        _make_npz(
            val_path,
            own_stones=[(7, 7)],
            opp_stones=[(7, 8)],
            policy_weights={(7, 6): 1},
            outcome=(0.6, 0.3, 0.1),
        )

        samples = load_shard(train_path)
        assert len(samples) == 1

        config = KatagoPretrainConfig(
            shards=1,
            val_shards=1,
            limit_per_shard=1,
            epochs=1,
            batch_size=1,
            tactical_simulations=1,
            seed=0,
            output_dir=str(run_dir / "run"),
        )
        result = run_katago_pretrain(
            config,
            data_dir=run_dir / "data",
            log=None,
        )

        assert result["train_samples"] == 1
        assert result["val_samples"] == 1
        assert result["history"]
        assert result["after_val"]["samples"] == 1
        assert (run_dir / "run" / "weights.pt").is_file()
        assert (run_dir / "run" / "summary.json").is_file()
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
