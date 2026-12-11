"""ReplayBuffer 的测试：容量、淘汰、抽样。"""

import random

import pytest

from ozean_v4.env.board import SIZE, new_game
from ozean_v4.selfplay import Sample
from ozean_v4.train.buffer import ReplayBuffer


def make_sample(tag: float) -> Sample:
    pi = [0.0] * (SIZE * SIZE)
    pi[7 * SIZE + 7] = 1.0
    return Sample(position=new_game(), pi=tuple(pi), z=tag)


def test_add_and_len():
    buffer = ReplayBuffer(capacity=10)
    buffer.add([make_sample(1.0), make_sample(-1.0)])

    assert len(buffer) == 2


def test_capacity_drops_oldest():
    buffer = ReplayBuffer(capacity=3)
    buffer.add([make_sample(1.0), make_sample(2.0), make_sample(3.0)])
    buffer.add([make_sample(4.0)])

    assert len(buffer) == 3
    assert [sample.z for sample in buffer.samples] == [2.0, 3.0, 4.0]


def test_sample_returns_requested_count():
    buffer = ReplayBuffer(capacity=10)
    buffer.add([make_sample(float(i)) for i in range(5)])

    picked = buffer.sample(3, rng=random.Random(0))

    assert len(picked) == 3
    assert all(sample in buffer.samples for sample in picked)


def test_sample_larger_than_buffer_returns_all():
    buffer = ReplayBuffer(capacity=10)
    buffer.add([make_sample(float(i)) for i in range(2)])

    picked = buffer.sample(100, rng=random.Random(0))

    assert len(picked) == 2


def test_empty_buffer_cannot_sample():
    buffer = ReplayBuffer()

    with pytest.raises(ValueError):
        buffer.sample(1)
