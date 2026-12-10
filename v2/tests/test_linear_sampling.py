"""根节点 δ/T 退火 softmax 抽样：行为测试。"""

import random

import pytest

from gomoku_v2.bots.linear_search_player import LinearSearchPlayer
from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.rl.linear.model import DEFAULT_WEIGHTS


def a_position(plies=12, seed=5):
    rng = random.Random(seed)
    position = new_game()
    for _ in range(plies):
        options = candidates(position.board, 3)
        position = play(position, rng.choice(options))
    return position


def player(**kwargs):
    return LinearSearchPlayer(list(DEFAULT_WEIGHTS), **kwargs)


# ---------------------------------------------------------------- 退火


def test_annealing_goes_down_and_has_a_floor():
    bot = player(delta_start=0.15, delta_min=0.04, delta_decay=0.85,
                 temperature_start=0.10, temperature_min=0.02, temperature_decay=0.90)

    delta0, temp0 = bot._anneal(0)
    delta5, temp5 = bot._anneal(5)
    delta100, temp100 = bot._anneal(100)

    assert delta0 == pytest.approx(0.15)
    assert delta5 < delta0
    assert delta100 == pytest.approx(0.04)
    assert temp0 == pytest.approx(0.10)
    assert temp5 < temp0
    assert temp100 == pytest.approx(0.02)


# ---------------------------------------------------------------- pure 选择


def test_greedy_takes_the_best_and_never_samples():
    bot = player(selection="greedy")
    values = [((7, 7), 0.40), ((7, 8), 0.39), ((7, 9), 0.10)]

    for _ in range(20):
        assert bot._maybe_sample(values, ply=0) == (7, 7)


def test_softmax_stays_inside_the_delta_neighbourhood():
    bot = player(selection="softmax", delta_start=0.05, delta_min=0.05,
                 delta_decay=1.0, temperature_start=0.02, temperature_min=0.02,
                 temperature_decay=1.0, rng=random.Random(0))
    values = [((7, 7), 0.500), ((7, 8), 0.480), ((7, 9), 0.100)]

    chosen = {bot._maybe_sample(values, ply=4) for _ in range(200)}

    assert (7, 9) not in chosen          # 差太远，被 δ 截断
    assert chosen <= {(7, 7), (7, 8)}    # 只在邻域里抽


def test_softmax_is_reproducible_with_the_same_seed():
    first = player(selection="softmax", rng=random.Random(42))
    second = player(selection="softmax", rng=random.Random(42))
    position = a_position()

    assert first.choose(position) == second.choose(position)


def test_softmax_can_pick_a_different_move_than_greedy():
    """δ=0.15 时两个接近的分值都应有机会被抽到。"""
    bot = player(selection="softmax", delta_start=0.15, delta_min=0.15,
                 delta_decay=1.0, temperature_start=0.10, temperature_min=0.10,
                 temperature_decay=1.0, rng=random.Random(7))
    values = [((7, 7), 0.500), ((7, 8), 0.499)]

    picked = {bot._maybe_sample(values, ply=0) for _ in range(100)}

    assert len(picked) == 2


# ---------------------------------------------------------------- 对局路径


def test_guard_still_wins_before_sampling():
    board = [list(row) for row in new_game().board]
    for col in (5, 6, 7, 8):
        board[7][col] = BLACK
    board[0][0] = WHITE
    from gomoku_v2.core.position import Position

    position = Position(board=tuple(tuple(r) for r in board), turn=BLACK, last_move=(0, 0))
    bot = player(selection="softmax", rng=random.Random(1), time_limit_ms=200, max_depth=3)

    assert bot.choose(position) in {(7, 4), (7, 9)}


def test_search_with_sampling_returns_a_legal_move():
    position = a_position()
    bot = player(selection="softmax", time_limit_ms=100, max_depth=3, rng=random.Random(3))

    move = bot.choose(position)

    assert move in candidates(position.board, 3)


def test_bad_selection_is_rejected():
    with pytest.raises(ValueError):
        player(selection="random")
