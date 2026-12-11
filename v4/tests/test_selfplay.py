"""自博弈的测试：记录形状、z 的视角、截断、真实 MCTS 一局。"""

import random

import pytest

from ozean_v4.env.board import BLACK, SIZE, WHITE
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet
from ozean_v4.players import MCTSPlayer
from ozean_v4.selfplay import play_game


class ScriptedPlayer:
    """按固定剧本落子的玩家，用来测试记录和 z。"""

    def __init__(self, moves):
        self.moves = list(moves)
        self.index = 0

    def choose_with_pi(self, position, *, add_noise=False, temperature=0.0):
        move = self.moves[self.index]
        self.index += 1
        pi = [0.0] * (SIZE * SIZE)
        pi[move[0] * SIZE + move[1]] = 1.0
        return move, pi


def test_record_has_correct_z_perspective():
    # 黑：row 7 的 3,4,5,6,7 → 第 5 手成五；
    # 白：row 0 的 0,1,2,3，不干扰。
    black = ScriptedPlayer([(7, 3), (7, 4), (7, 5), (7, 6), (7, 7)])
    white = ScriptedPlayer([(0, 0), (0, 1), (0, 2), (0, 3)])

    record = play_game(black, white, max_plies=20, add_noise=False, temperature=1.0)

    assert record.winner == BLACK
    assert record.finished is True
    assert record.plies == 9
    assert len(record.samples) == 9

    for sample in record.samples:
        assert len(sample.pi) == SIZE * SIZE
        assert sum(sample.pi) == pytest.approx(1.0)
        expected = 1.0 if sample.position.turn == BLACK else -1.0
        assert sample.z == expected


def test_truncated_game_has_zero_z_and_finished_false():
    black = ScriptedPlayer([(7, 7), (6, 6)])
    white = ScriptedPlayer([(0, 0), (0, 1)])

    record = play_game(black, white, max_plies=2, add_noise=False, temperature=1.0)

    assert record.finished is False
    assert record.winner is None
    assert record.plies == 2
    assert all(sample.z == 0.0 for sample in record.samples)


def test_real_mcts_self_play_has_no_illegal_moves():
    evaluator = NetEvaluator(OzeanNet())
    player = MCTSPlayer(
        evaluator,
        simulations=3,
        rng=random.Random(0),
    )

    record = play_game(
        player,
        player,
        max_plies=3,
        add_noise=False,
        temperature=0.0,
    )

    assert record.plies == 3
    assert not record.finished
    assert len(record.samples) == 3

    # play_game 内部调用 play()，非法落子会直接抛 ValueError；
    # 能走到这里就说明 3 手都合法。
    for sample in record.samples:
        assert sample.position.turn in (BLACK, WHITE)
        assert sum(sample.pi) == pytest.approx(1.0)
