"""前置 2 的测试：人机对弈的会话（不涉及 HTTP）。"""

import pytest

from gomoku_v2.arena.session import Session
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.core.position import BLACK, WHITE


def test_human_moves_first_then_bot_replies():
    session = Session(RandomPlayer(seed=1), human_color=BLACK)
    assert session.snapshot()["turn"] == BLACK

    data = session.human_move((7, 7))

    assert len(session.moves) == 2            # 人一手 + bot 一手
    assert data["turn"] == BLACK              # 又轮到人
    assert data["last_move"] is not None


def test_human_as_white_means_bot_opens():
    session = Session(RandomPlayer(seed=2), human_color=WHITE)

    data = session.snapshot()

    assert data["turn"] == WHITE              # bot 已经先走了一手
    assert len(session.moves) == 1


def test_human_cannot_play_out_of_turn():
    from gomoku_v2.core.rules import play

    session = Session(RandomPlayer(seed=3), human_color=BLACK)
    session.position = play(session.position, (0, 0))   # 手动拨到"轮到白"

    with pytest.raises(ValueError):
        session.human_move((7, 7))


def test_human_move_rejects_an_occupied_cell():
    session = Session(RandomPlayer(seed=4), human_color=BLACK)
    session.human_move((7, 7))

    with pytest.raises(ValueError):
        session.human_move((7, 7))
