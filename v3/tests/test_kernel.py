"""C++ 内核：与纯 Python 等价，且缺失时自动退化。"""

import random

import pytest

from gomoku3.env.candidates import candidates
from gomoku3.env.board import new_game, play
from gomoku3.models.linear import kernel
from gomoku3.models.linear.model import LinearModel


def a_position(plies=20, seed=3):
    rng = random.Random(seed)
    position = new_game()
    for _ in range(plies):
        options = candidates(position.board, 3)
        if not options:
            break
        position = play(position, rng.choice(options))
    return position


def test_kernel_is_optional_but_usable_when_built():
    assert isinstance(kernel.available(), bool)


def test_kernel_matches_the_python_reference():
    if not kernel.available():
        pytest.skip("native kernel 未编译")

    position = a_position()
    model = LinearModel()
    moves = candidates(position.board, 3)

    fast = kernel.score_candidates(position.board, position.turn, moves, model.weights)
    slow = kernel.score_python(position.board, position.turn, moves, model.weights)

    assert len(fast) == len(moves)
    for left, right in zip(fast, slow):
        assert left == pytest.approx(right, abs=1e-6)


def test_model_evaluate_agrees_with_single_score():
    position = a_position(plies=12, seed=5)
    model = LinearModel()
    moves = candidates(position.board, 3)[:12]

    batch = model.evaluate(position.board, position.turn, moves)
    single = [model.score(position.board, move, position.turn) for move in moves]

    for left, right in zip(batch, single):
        assert left == pytest.approx(right, abs=1e-6)


def test_fallback_works_when_dll_is_missing(monkeypatch):
    monkeypatch.setenv("GOMOKU_KERNEL_DLL", str(__file__ + ".absent.dll"))
    kernel.reset_cache()
    try:
        assert kernel.available() is False
        position = a_position(plies=8, seed=6)
        model = LinearModel()
        moves = candidates(position.board, 3)
        result = kernel.score_candidates(position.board, position.turn, moves, model.weights)
        expected = kernel.score_python(position.board, position.turn, moves, model.weights)
        for left, right in zip(result, expected):
            assert left == pytest.approx(right, abs=1e-9)
    finally:
        kernel.reset_cache()
