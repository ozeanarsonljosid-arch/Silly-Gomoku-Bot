"""A 方案的测试：开局两档（前两手更随机，之后收紧）。"""

import random

import pytest

from gomoku_v2.features import BLACK, EMPTY
from gomoku_v2.rl.linear.policy import (
    DEFAULT_GAP,
    DEFAULT_TEMPERATURE,
    OPENING_GAP,
    OPENING_TEMPERATURE,
    choose_soft,
    sample_params,
)


def empty_board():
    return [[EMPTY] * 15 for _ in range(15)]


class DummyModel:
    """只按预设分数打分，专门用来验证抽样层。"""

    def __init__(self, scores):
        self._scores = scores

    def score(self, board, move, player):
        return self._scores[move]

    def scores(self, board, player, moves):
        return [self._scores[move] for move in moves]


def test_sample_params_switch_at_the_boundary():
    assert sample_params(0) == (OPENING_TEMPERATURE, OPENING_GAP)
    assert sample_params(1) == (OPENING_TEMPERATURE, OPENING_GAP)
    assert sample_params(2) == (DEFAULT_TEMPERATURE, DEFAULT_GAP)
    assert sample_params(None) == (DEFAULT_TEMPERATURE, DEFAULT_GAP)


def test_explicit_parameters_override_the_tier():
    model = DummyModel({(0, 0): 1.0, (0, 1): 0.1})
    picks = {
        choose_soft(model, empty_board(), BLACK, [(0, 0), (0, 1)],
                    random.Random(seed), temperature=0.02, gap=0.05, ply=0)
        for seed in range(50)
    }

    assert picks == {(0, 0)}          # 显式 gap 生效，开局档被覆盖


def test_opening_keeps_near_best_but_play_drops_it():
    model = DummyModel({(0, 0): 1.0, (0, 1): 0.90})
    moves = [(0, 0), (0, 1)]

    opening_picks = {
        choose_soft(model, empty_board(), BLACK, moves, random.Random(seed), ply=0)
        for seed in range(80)
    }
    play_picks = {
        choose_soft(model, empty_board(), BLACK, moves, random.Random(seed), ply=5)
        for seed in range(80)
    }

    assert (0, 1) in opening_picks      # 差 0.10 < 0.15，开局可能选
    assert play_picks == {(0, 0)}       # 差 0.10 > 0.05，中盘必选最好


def test_guard_still_wins_in_the_opening():
    board = empty_board()
    for col in (5, 6, 7, 8):
        board[7][col] = BLACK
    board[7][4] = EMPTY

    model = DummyModel({(7, 9): 0.0, (0, 0): 5.0})
    move = choose_soft(model, board, BLACK, [(7, 9), (0, 0)], random.Random(1), ply=0)

    assert move == (7, 9)


def test_same_seed_same_move_either_tier():
    model = DummyModel({(0, 0): 1.0, (0, 1): 0.95})
    moves = [(0, 0), (0, 1)]

    for ply in (0, 5):
        first = choose_soft(model, empty_board(), BLACK, moves, random.Random(9), ply=ply)
        second = choose_soft(model, empty_board(), BLACK, moves, random.Random(9), ply=ply)
        assert first == second


@pytest.mark.parametrize("kwargs", [{"temperature": 0.0}, {"gap": -0.1}])
def test_bad_parameters_still_rejected_in_opening(kwargs):
    model = DummyModel({(0, 0): 1.0})
    with pytest.raises(ValueError):
        choose_soft(model, empty_board(), BLACK, [(0, 0)], random.Random(1), ply=0, **kwargs)
