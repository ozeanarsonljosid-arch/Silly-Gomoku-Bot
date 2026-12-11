"""P5 评估测试：随机玩家、固定开局、交替黑白、计数。"""

import random

import pytest

from ozean_v4.env.board import BLACK, WHITE, legal_moves, new_game
from ozean_v4.eval import evaluate, play_one
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet
from ozean_v4.players import MCTSPlayer, RandomPlayer


class ScriptedPlayer:
    def __init__(self, moves):
        self.moves = list(moves)
        self.index = 0

    def choose(self, position):
        move = self.moves[self.index]
        self.index += 1
        return move


def test_random_player_always_returns_a_legal_point():
    player = RandomPlayer(rng=random.Random(0))
    position = new_game()
    legal = set(legal_moves(position))

    for _ in range(20):
        move = player.choose(position)
        assert move in legal


def test_play_one_scripted_black_wins():
    black = ScriptedPlayer([(7, 3), (7, 4), (7, 5), (7, 6), (7, 7)])
    white = ScriptedPlayer([(0, 0), (0, 1), (0, 2), (0, 3)])

    result = play_one(black, white, opening=(), max_plies=20)

    assert result.winner == BLACK
    assert result.finished is True


def test_evaluate_alternates_colors_and_counts():
    model = RandomPlayer(rng=random.Random(1))
    opponent = RandomPlayer(rng=random.Random(2))

    result = evaluate(
        model,
        opponent,
        games=4,
        openings=(((7, 7), (8, 8)),),
        max_plies=20,
    )

    assert result.games == 4
    assert result.wins + result.losses + result.draws + result.unfinished == 4
    assert result.finished_games == result.wins + result.losses + result.draws
    assert result.colors == (BLACK, WHITE, BLACK, WHITE)
    assert len(result.outcomes) == 4

    if result.finished_games:
        assert result.win_rate == result.wins / result.finished_games
        assert result.score_rate == (result.wins + 0.5 * result.draws) / result.finished_games
    else:
        assert result.win_rate == 0.0
        assert result.score_rate == 0.0


def test_evaluate_runs_with_a_real_mcts_player():
    evaluator = NetEvaluator(OzeanNet())
    model = MCTSPlayer(evaluator, simulations=3, rng=random.Random(0))
    opponent = RandomPlayer(rng=random.Random(1))

    result = evaluate(
        model,
        opponent,
        games=1,
        openings=(((7, 7), (8, 8)),),
        max_plies=4,
    )

    assert result.games == 1
    assert result.wins + result.losses + result.draws + result.unfinished == 1


def test_truncated_games_are_not_counted_as_draws():
    model = RandomPlayer(rng=random.Random(3))
    opponent = RandomPlayer(rng=random.Random(4))

    result = evaluate(
        model,
        opponent,
        games=2,
        openings=(((7, 7), (8, 8)),),
        max_plies=2,
    )

    assert result.unfinished == 2
    assert result.draws == 0
    assert result.finished_games == 0
    assert result.outcomes == ("unfinished", "unfinished")


def test_evaluate_rejects_zero_games():
    with pytest.raises(ValueError):
        evaluate(
            RandomPlayer(),
            RandomPlayer(),
            games=0,
        )
