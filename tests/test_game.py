"""规则层测试：落子、轮换、拒绝非法手。

这一层是纯 Python 对象，不碰网络，所以跑得飞快。
"""

import pytest

from gomoku_dp.game import BLACK, WHITE, Game, IllegalMove


def test_first_move_is_black_then_turn_switches():
    game = Game()
    game.play(7, 7)
    assert game.board[7][7] == BLACK
    assert game.turn == WHITE


def test_second_move_is_white():
    game = Game()
    game.play(7, 7)
    game.play(7, 8)
    assert game.board[7][8] == WHITE
    assert game.turn == BLACK


def test_occupied_cell_is_rejected():
    game = Game()
    game.play(7, 7)
    with pytest.raises(IllegalMove) as caught:
        game.play(7, 7)
    assert caught.value.code == "occupied"


def test_out_of_range_is_rejected():
    game = Game()
    for row, col in [(-1, 0), (0, -1), (15, 0), (0, 15)]:
        with pytest.raises(IllegalMove) as caught:
            game.play(row, col)
        assert caught.value.code == "out_of_range"


def test_non_integer_is_rejected():
    game = Game()
    with pytest.raises(IllegalMove) as caught:
        game.play("7", 7)  # type: ignore[arg-type]
    assert caught.value.code == "bad_request"


def test_state_has_the_three_fields_the_contract_promises():
    state = Game().state()
    assert set(state) == {"board", "turn", "status"}
    assert len(state["board"]) == 15
    assert len(state["board"][0]) == 15
    assert state["status"] == "playing"

def test_legal_moves_is_225_on_empty_board():
    assert len(Game().legal_moves()) == 225


def test_play_random_picks_a_legal_cell_and_switches_turn():
    import random

    game = Game()
    row, col = game.play_random(random.Random(42))
    assert game.board[row][col] == BLACK
    assert game.turn == WHITE
    assert len(game.legal_moves()) == 224


def test_play_random_never_reuses_a_cell():
    import random

    game = Game()
    rng = random.Random(7)
    seen = set()
    for _ in range(30):
        seen.add(game.play_random(rng))
    assert len(seen) == 30

# ---------- 胜负判定（第 2 关）----------

def _play(game, moves):
    for row, col in moves:
        game.play(row, col)


def test_horizontal_five_wins():
    game = Game()
    _play(game, [(7, 0), (0, 0), (7, 1), (0, 1), (7, 2), (0, 2), (7, 3), (0, 3), (7, 4)])
    assert game.status == "black_win"


def test_vertical_five_wins():
    game = Game()
    _play(game, [(0, 7), (0, 0), (1, 7), (0, 1), (2, 7), (0, 2), (3, 7), (0, 3), (4, 7)])
    assert game.status == "black_win"


def test_diagonal_five_wins():
    game = Game()
    _play(game, [(0, 0), (14, 14), (1, 1), (13, 14), (2, 2), (12, 14), (3, 3), (11, 14), (4, 4)])
    assert game.status == "black_win"


def test_anti_diagonal_five_wins():
    game = Game()
    _play(game, [(4, 0), (14, 14), (3, 1), (13, 14), (2, 2), (12, 14), (1, 3), (11, 14), (0, 4)])
    assert game.status == "black_win"


def test_four_in_a_row_is_not_a_win():
    game = Game()
    _play(game, [(7, 0), (0, 0), (7, 1), (0, 1), (7, 2), (0, 2), (7, 3)])
    assert game.status == "playing"


def test_white_can_win_too():
    game = Game()
    _play(game, [(0, 0), (7, 0), (0, 1), (7, 1), (0, 2), (7, 2), (0, 3), (7, 3), (2, 5), (7, 4)])
    assert game.status == "white_win"


def test_mixed_colours_do_not_count():
    game = Game()
    game.board[7][0:3] = [BLACK, BLACK, WHITE]
    game.board[7][3:5] = [BLACK, BLACK]
    assert game._has_five(BLACK) is False


def test_six_in_a_row_still_wins():
    game = Game()
    game.board[7][0:6] = [BLACK] * 6
    assert game._has_five(BLACK) is True


def test_no_more_moves_after_a_win():
    game = Game()
    _play(game, [(7, 0), (0, 0), (7, 1), (0, 1), (7, 2), (0, 2), (7, 3), (0, 3), (7, 4)])
    with pytest.raises(IllegalMove) as caught:
        game.play(9, 9)
    assert caught.value.code == "game_over"
