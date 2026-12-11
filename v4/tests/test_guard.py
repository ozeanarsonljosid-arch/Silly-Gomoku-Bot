"""战术护栏测试：立刻成五、必须堵五、无强制步、可关闭。"""

import pytest

from ozean_v4.env.board import BLACK, WHITE, Position, empty_board, new_game
from ozean_v4.guard import guard_pi, tactical_move
from ozean_v4.players import MCTSPlayer


def position_with(stones, last_move, turn=BLACK):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(
        board=tuple(tuple(row) for row in board),
        turn=turn,
        last_move=last_move,
    )


def raising_evaluator(position):
    raise AssertionError("护栏命中时不应该调用网络/MCTS")


def test_tactical_move_takes_immediate_win():
    position = position_with(
        [(7, col, BLACK) for col in range(3, 7)],
        last_move=(7, 6),
        turn=BLACK,
    )

    move = tactical_move(position)

    assert move in {(7, 2), (7, 7)}


def test_tactical_move_blocks_opponent_five():
    # 白四连 3-6，左端 (7,2) 已被黑堵，只剩 (7,7)。
    position = position_with(
        [(7, 2, BLACK)] + [(7, col, WHITE) for col in range(3, 7)],
        last_move=(7, 6),
        turn=BLACK,
    )

    assert tactical_move(position) == (7, 7)


def test_tactical_move_is_none_without_forced_move():
    assert tactical_move(new_game()) is None


def test_tactical_move_is_none_on_terminal_position():
    position = position_with(
        [(7, col, BLACK) for col in range(3, 8)],
        last_move=(7, 7),
        turn=WHITE,
    )

    assert tactical_move(position) is None


def test_mcts_player_uses_guard_without_calling_search():
    position = position_with(
        [(7, 2, BLACK)] + [(7, col, WHITE) for col in range(3, 7)],
        last_move=(7, 6),
        turn=BLACK,
    )
    player = MCTSPlayer(
        raising_evaluator,
        simulations=1,
        use_guard=True,
    )

    move, pi = player.choose_with_pi(position)

    assert move == (7, 7)
    assert sum(pi) == pytest.approx(1.0)
    assert pi[7 * 15 + 7] == 1.0


def test_mcts_player_can_disable_guard():
    position = position_with(
        [(7, 2, BLACK)] + [(7, col, WHITE) for col in range(3, 7)],
        last_move=(7, 6),
        turn=BLACK,
    )
    player = MCTSPlayer(
        raising_evaluator,
        simulations=1,
        use_guard=False,
    )

    with pytest.raises(AssertionError):
        player.choose(position)


def test_guard_pi_is_one_hot():
    pi = guard_pi((7, 7))

    assert len(pi) == 225
    assert pi[7 * 15 + 7] == 1.0
    assert sum(pi) == 1.0

def test_second_level_guard_blocks_an_open_three():
    # 白活三 (7,5)(7,6)(7,7)，轮到黑；二级护栏应占一个制造点。
    position = position_with(
        [(7, col, WHITE) for col in range(5, 8)],
        last_move=(7, 7),
        turn=BLACK,
    )
    player = MCTSPlayer(raising_evaluator, simulations=1, use_guard=True)

    move, pi = player.choose_with_pi(position)

    assert move in {(7, 4), (7, 8)}
    assert sum(pi) == pytest.approx(1.0)


def test_second_level_guard_makes_an_open_four():
    # 黑活三 (7,5)(7,6)(7,7)，轮到黑；应做活四。
    position = position_with(
        [(7, col, BLACK) for col in range(5, 8)],
        last_move=(7, 7),
        turn=BLACK,
    )
    player = MCTSPlayer(raising_evaluator, simulations=1, use_guard=True)

    move, _ = player.choose_with_pi(position)

    assert move in {(7, 4), (7, 8)}


def test_immediate_win_has_priority_over_blocking_a_three():
    # 黑有四连可赢；白也有活三。应先赢，不是先防。
    position = position_with(
        [(7, col, BLACK) for col in range(3, 7)]
        + [(9, col, WHITE) for col in range(5, 8)],
        last_move=(9, 7),
        turn=BLACK,
    )
    move = tactical_move(position)

    assert move in {(7, 2), (7, 7)}

