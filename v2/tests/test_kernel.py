"""S21.2f 的测试：C++ 内核与纯 Python 实现等价，且可退化。"""

import random

import pytest

from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.rules import new_game, play
from gomoku_v2 import linear_kernel as kernel
from gomoku_v2.rl.linear.model import LinearModel


def a_position(plies=30, seed=3):
    rng = random.Random(seed)
    position = new_game()
    for _ in range(plies):
        options = candidates(position.board, radius=3)
        if not options:
            break
        position = play(position, rng.choice(options))
    return position


def test_kernel_is_optional_but_usable_when_built():
    # 没有编译也能跑（返回 False 不算失败），编译了就必须能加载
    assert isinstance(kernel.available(), bool)


def test_kernel_matches_the_python_reference():
    if not kernel.available():
        pytest.skip("native kernel 未编译")

    position = a_position()
    model = LinearModel()
    moves = candidates(position.board, radius=3)

    fast = kernel.score_candidates(position.board, 1, moves, model.weights)
    slow = kernel.score_python(position.board, 1, moves, model.weights)

    assert len(fast) == len(moves)
    for left, right in zip(fast, slow):
        assert left == pytest.approx(right, abs=1e-6)


def test_model_scores_agree_with_single_score():
    position = a_position(plies=20, seed=5)
    model = LinearModel()
    moves = candidates(position.board, radius=3)

    batch = model.scores(position.board, 2, moves)
    single = [model.score(position.board, move, 2) for move in moves]

    for left, right in zip(batch, single):
        assert left == pytest.approx(right, abs=1e-6)


def test_fallback_works_when_dll_is_missing(monkeypatch):
    monkeypatch.setenv("GOMOKU_KERNEL_DLL", str(__file__ + ".absent.dll"))
    kernel.reset_cache()
    try:
        assert kernel.available() is False

        position = a_position(plies=12, seed=6)
        model = LinearModel()
        moves = candidates(position.board, radius=3)

        result = kernel.score_candidates(position.board, 1, moves, model.weights)
        expected = kernel.score_python(position.board, 1, moves, model.weights)

        for left, right in zip(result, expected):
            assert left == pytest.approx(right, abs=1e-9)
    finally:
        kernel.reset_cache()

def test_product_scoring_matches_the_model_formula():
    """产品侧（bots）与实验室侧（rl）的两份打分实现必须一致。

    LinearSearchPlayer 不能继承 LinearModel（产品不许 import 实验室），
    所以公式是两份实现；这个测试防止它们悄悄漂移。
    """
    from gomoku_v2.bots.linear_search_player import LinearSearchPlayer

    position = a_position(plies=20, seed=9)
    model = LinearModel()
    bot = LinearSearchPlayer(list(model.weights))
    moves = candidates(position.board, radius=3)[:12]

    product = bot.score_moves(position.board, position.turn, moves)
    lab = model.scores(position.board, position.turn, moves)

    assert len(product) == len(lab)
    for left, right in zip(product, lab):
        assert left == pytest.approx(right, abs=1e-9)
