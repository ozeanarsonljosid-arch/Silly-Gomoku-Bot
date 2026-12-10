"""登记处测试：默认名字有效、未知名字返回 None、标签齐全。"""

from gomoku_v2.bots.linear_search_player import LinearSearchPlayer
from gomoku_v2.bots.player import Player
from gomoku_v2.bots.registry import AVAILABLE, DEFAULT_BOT, labels, make_bot


def test_default_bot_is_available():
    assert DEFAULT_BOT in AVAILABLE
    assert make_bot(DEFAULT_BOT) is not None


def test_every_available_name_builds_a_player():
    for name in AVAILABLE:
        player = make_bot(name)
        assert isinstance(player, Player), name


def test_linear_bot_carries_the_v2_weights():
    player = make_bot("linear")

    assert isinstance(player, LinearSearchPlayer)
    assert len(player.weights) == 64


def test_unknown_name_returns_none():
    assert make_bot("mcts") is None


def test_labels_cover_every_available_name():
    table = labels()

    assert set(table) == set(AVAILABLE)
    assert all(isinstance(value, str) and value for value in table.values())
