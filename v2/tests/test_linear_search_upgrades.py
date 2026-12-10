"""S22.3b 的测试：Zobrist 可逆、置换表一致、时间预算、威胁延伸。"""

import time

import pytest

from gomoku_v2.bots import zobrist
from gomoku_v2.bots.linear_search_player import LinearSearchPlayer
from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.rl.linear.model import DEFAULT_WEIGHTS


def weights():
    return list(DEFAULT_WEIGHTS)


def a_position(plies=20, seed=3):
    import random

    rng = random.Random(seed)
    position = new_game()
    for _ in range(plies):
        options = candidates(position.board, 3)
        if not options:
            break
        position = play(position, rng.choice(options))
    return position


# ---------------------------------------------------------------- Zobrist


def test_toggle_is_reversible():
    zobrist.init_table(seed=1)
    board = new_game().board
    h = zobrist.board_hash(board, BLACK)
    once = zobrist.toggle(h, 7, 7, BLACK)
    twice = zobrist.toggle(once, 7, 7, BLACK)

    assert twice == h


def test_same_board_same_hash():
    zobrist.init_table(seed=2)
    board = [list(row) for row in new_game().board]
    board[7][7] = BLACK
    board[7][8] = WHITE

    same = [list(row) for row in new_game().board]
    same[7][7] = BLACK
    same[7][8] = WHITE

    assert zobrist.board_hash(board, BLACK) == zobrist.board_hash(same, BLACK)
    assert zobrist.board_hash(board, BLACK) != zobrist.board_hash(board, WHITE)


def test_hash_incremental_matches_full():
    zobrist.init_table(seed=3)
    position = new_game()
    h = zobrist.board_hash(position.board, BLACK)
    for move in [(7, 7), (7, 8), (8, 8)]:
        h = zobrist.switch_turn(zobrist.toggle(h, move[0], move[1], position.turn))
        position = play(position, move)
    assert h == zobrist.board_hash(position.board, position.turn)


def test_switch_turn_changes_hash():
    zobrist.init_table(seed=4)
    board = new_game().board
    assert zobrist.board_hash(board, BLACK) != zobrist.board_hash(board, WHITE)


# ---------------------------------------------------------------- 搜索增强


def test_tt_does_not_change_the_move():
    position = a_position()
    plain = LinearSearchPlayer(weights(), depth=2, use_tt=False)
    cached = LinearSearchPlayer(weights(), depth=2, use_tt=True)

    assert plain.choose(position) == cached.choose(position)


def test_budgeted_search_returns_a_legal_move_in_budget():
    position = a_position()
    player = LinearSearchPlayer(weights(), max_depth=5, time_limit_ms=50)

    started = time.perf_counter()
    move = player.choose(position)
    elapsed = time.perf_counter() - started

    assert move in candidates(position.board, 3)
    assert elapsed < 2.0          # 预算 50ms，留足调度余量


def test_budgeted_search_with_tt_and_quiescence_runs():
    position = a_position()
    player = LinearSearchPlayer(weights(), max_depth=3, time_limit_ms=200,
                                use_tt=True, quiescence=True)

    move = player.choose(position)

    assert move in candidates(position.board, 3)


def test_quiescence_finds_an_immediate_win():
    from gomoku_v2.core.position import Position

    board = [list(row) for row in new_game().board]
    for col in (5, 6, 7, 8):
        board[7][col] = BLACK
    board[0][0] = WHITE
    position = Position(board=tuple(tuple(r) for r in board), turn=BLACK, last_move=(0, 0))

    player = LinearSearchPlayer(weights(), depth=1, quiescence=True)
    assert player.choose(position) in {(7, 4), (7, 9)}


def test_bad_budget_parameters_still_rejected():
    with pytest.raises(ValueError):
        LinearSearchPlayer(weights(), depth=0)
