"""MCTSPlayer 的测试：返回合法落子、π 合法、choose 只返回落子。"""

import random

import pytest

from ozean_v4.env.board import EMPTY, SIZE, new_game
from ozean_v4.players import MCTSPlayer


def uniform_evaluator(position):
    return [0.0] * (SIZE * SIZE), 0.0


def test_choose_with_pi_returns_legal_move_and_pi():
    player = MCTSPlayer(
        uniform_evaluator,
        simulations=20,
        rng=random.Random(1),
    )
    move, pi = player.choose_with_pi(new_game(), temperature=0.0)

    assert 0 <= move[0] < SIZE
    assert 0 <= move[1] < SIZE
    assert new_game().board[move[0]][move[1]] == EMPTY
    assert len(pi) == SIZE * SIZE
    assert sum(pi) == pytest.approx(1.0)


def test_choose_returns_only_the_move():
    player = MCTSPlayer(
        uniform_evaluator,
        simulations=10,
        rng=random.Random(2),
    )
    move = player.choose(new_game())

    assert isinstance(move, tuple)
    assert len(move) == 2
