"""players/agent.py 的测试：护栏优先、greedy、可复现抽样、搜索合法。"""

import random

import pytest

from gomoku3.env.board import BLACK, WHITE, Position, empty_board
from gomoku3.env.candidates import candidates
from gomoku3.models.linear.model import LinearModel
from gomoku3.players.agent import Agent


def make(stones, turn):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(board=tuple(tuple(row) for row in board), turn=turn, last_move=(0, 0))


def test_guard_takes_the_win_before_anything_else():
    position = make([(7, c, BLACK) for c in range(3, 7)], BLACK)
    agent = Agent(LinearModel(), strategy="search", budget_ms=100)
    assert agent.choose(position) in {(7, 2), (7, 7)}


def test_greedy_matches_the_model_best_move():
    position = make([(7, 7, BLACK), (8, 8, WHITE), (7, 6, BLACK)], BLACK)
    model = LinearModel()
    moves = candidates(position.board, 3)
    expected = model.best_move(position.board, position.turn, moves)
    agent = Agent(model, strategy="greedy")
    assert agent.choose(position) == expected


def test_sample_is_reproducible_with_the_same_seed():
    position = make([(7, 7, BLACK), (8, 8, WHITE), (7, 6, BLACK), (6, 6, WHITE)], BLACK)
    first = Agent(LinearModel(), strategy="sample", rng=random.Random(3))
    second = Agent(LinearModel(), strategy="sample", rng=random.Random(3))
    assert first.choose(position) == second.choose(position)


def test_search_returns_a_legal_move_and_records_depth():
    position = make([(7, 7, BLACK), (8, 8, WHITE), (7, 6, BLACK)], BLACK)
    agent = Agent(LinearModel(), strategy="search", budget_ms=150, max_depth=2)
    move = agent.choose(position)
    assert move in set(candidates(position.board, 3))
    assert agent.last_depth >= 1


def test_unknown_strategy_is_rejected():
    with pytest.raises(ValueError):
        Agent(LinearModel(), strategy="mcts")
