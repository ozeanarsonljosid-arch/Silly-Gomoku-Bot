"""预训练测试：老师 softmax、v3 老师、假老师端到端。"""

import shutil
import uuid
from pathlib import Path

import pytest

from ozean_v4.env.board import SIZE, legal_moves, new_game
from ozean_v4.pretrain.pipeline import PretrainConfig, run_pretrain
from ozean_v4.pretrain.teacher import V3Teacher, teacher_policy

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


class FakeTeacher:
    """不给搜索，只把合法点均匀分布当作 π。"""

    def label(self, position):
        moves = legal_moves(position)
        share = 1.0 / len(moves)
        pi = [0.0] * (SIZE * SIZE)
        for row, col in moves:
            pi[row * SIZE + col] = share
        return pi


def test_teacher_policy_is_normalized_and_ordered():
    probs = teacher_policy([1.0, 2.0, 3.0])

    assert sum(probs) == pytest.approx(1.0)
    assert probs[2] > probs[1] > probs[0]


def test_teacher_policy_handles_terminal_scores():
    probs = teacher_policy([1_000_000.0, -1_000_000.0])

    assert sum(probs) == pytest.approx(1.0)
    assert probs[0] > 0.95


def test_v3_teacher_returns_a_distribution():
    teacher = V3Teacher(budget_ms=20, max_depth=1, top_k=4)
    pi = teacher.label(new_game())

    assert len(pi) == SIZE * SIZE
    assert sum(pi) == pytest.approx(1.0)
    assert all(value >= 0 for value in pi)


def test_run_pretrain_smoke_with_fake_teacher():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    config = PretrainConfig(
        games=1,
        selfplay_simulations=1,
        max_plies=4,
        teacher_budget_ms=10,
        teacher_depth=1,
        teacher_top_k=4,
        epochs=1,
        batch_size=2,
        tactical_simulations=1,
        seed=0,
        output_dir=str(run_dir),
    )
    try:
        result = run_pretrain(config, teacher=FakeTeacher(), log=None)

        assert result["samples"] > 0
        assert result["history"]
        assert result["before"]["bare"]["total"] == 8
        assert result["after"]["guard"]["total"] == 8
        assert (run_dir / "checkpoint.pt").is_file()
        assert (run_dir / "weights.pt").is_file()
        assert (run_dir / "summary.json").is_file()
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
