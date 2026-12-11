"""训练循环的测试：batch 形状、mask、过拟合小样本、checkpoint。"""

import random
import shutil
import uuid
from pathlib import Path

import torch

from ozean_v4.env.board import SIZE, new_game, play
from ozean_v4.net.model import OzeanNet
from ozean_v4.selfplay import Sample
from ozean_v4.train.loop import (
    load_checkpoint,
    make_batch,
    save_checkpoint,
    train,
    train_step,
)

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def one_hot_pi(row: int, col: int) -> tuple[float, ...]:
    pi = [0.0] * (SIZE * SIZE)
    pi[row * SIZE + col] = 1.0
    return tuple(pi)


def test_make_batch_shapes_and_legal_mask():
    # 黑下完 (7,7) 后，轮到白；这个格子不应出现在合法掩码里。
    position = play(new_game(), (7, 7))
    sample = Sample(position=position, pi=one_hot_pi(8, 8), z=0.5)

    batch = make_batch([sample])

    assert batch.states.shape == (1, 3, SIZE, SIZE)
    assert batch.target_pi.shape == (1, SIZE * SIZE)
    assert batch.target_z.shape == (1,)
    assert batch.legal.shape == (1, SIZE * SIZE)
    assert batch.target_pi.sum().item() == 1.0

    assert batch.legal[0, 7 * SIZE + 7].item() is False   # 已占格
    assert batch.legal[0, 8 * SIZE + 8].item() is True    # 空位


def test_training_overfits_a_tiny_batch():
    position = new_game()
    sample = Sample(position=position, pi=one_hot_pi(7, 7), z=1.0)
    samples = [sample] * 4

    model = OzeanNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    history = train(
        model,
        optimizer,
        samples,
        epochs=40,
        batch_size=4,
        rng=random.Random(0),
        log=None,
    )

    assert len(history) == 40
    assert history[-1]["total_loss"] < history[0]["total_loss"]
    assert history[-1]["policy_loss"] < history[0]["policy_loss"]
    assert history[-1]["value_loss"] < history[0]["value_loss"]


def test_checkpoint_roundtrip():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    try:
        position = new_game()
        sample = Sample(position=position, pi=one_hot_pi(7, 7), z=1.0)

        model = OzeanNet()
        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        train_step(model, optimizer, [sample])

        path = run_dir / "checkpoint.pt"
        save_checkpoint(model, optimizer, path, extra={"note": "p4"})

        restored = OzeanNet()
        restored_optimizer = torch.optim.Adam(restored.parameters(), lr=0.001)
        extra = load_checkpoint(restored, restored_optimizer, path)

        assert extra["note"] == "p4"
        for key, value in model.state_dict().items():
            assert torch.equal(value, restored.state_dict()[key])
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
