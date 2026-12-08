"""S4 的测试：随机玩家只给合法点，且不改局面。"""

import pytest

from gomoku_v2.bots.player import Player
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.core.position import EMPTY, SIZE
from gomoku_v2.core.rules import legal_moves, new_game, play


def test_random_player_returns_an_empty_cell():
    player = RandomPlayer(seed=1)
    position = new_game()
    row, col = player.choose(position)

    assert 0 <= row < SIZE and 0 <= col < SIZE
    assert position.board[row][col] == EMPTY


def test_random_player_avoids_taken_cells():
    player = RandomPlayer(seed=2)
    position = play(new_game(), (7, 7))
    for _ in range(20):
        assert player.choose(position) != (7, 7)


def test_random_player_never_mutates_the_position():
    player = RandomPlayer(seed=3)
    position = new_game()
    before = position.board
    player.choose(position)

    assert position.board == before


def test_random_player_can_fill_a_full_board():
    player = RandomPlayer(seed=4)
    position = new_game()
    while legal_moves(position):
        position = play(position, player.choose(position))

    assert not legal_moves(position)


def test_base_player_must_implement_choose():
    with pytest.raises(NotImplementedError):
        Player().choose(new_game())
