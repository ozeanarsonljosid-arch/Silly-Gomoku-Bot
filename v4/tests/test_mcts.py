"""mcts/search.py 的测试：能赢、能堵、π 合法、回传符号、PUCT 视角。"""

import random

import pytest

from ozean_v4.env.board import BLACK, EMPTY, SIZE, WHITE, Position, empty_board, new_game
from ozean_v4.mcts.node import Node
from ozean_v4.mcts.search import MCTS, backup


def position_with(stones, last_move, turn=BLACK):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(board=tuple(tuple(row) for row in board), turn=turn, last_move=last_move)


def uniform_evaluator(position):
    return [0.0] * (SIZE * SIZE), 0.0


def test_search_finds_immediate_win():
    # 黑在 row 7: 3,4,5,6；轮到黑，落 (7,2) 或 (7,7) 都成五
    position = position_with(
        [(7, col, BLACK) for col in range(3, 7)],
        last_move=(7, 6),
        turn=BLACK,
    )
    mcts = MCTS(uniform_evaluator, simulations=200, rng=random.Random(1))
    move, pi = mcts.search(position, temperature=0.0)

    assert move in {(7, 2), (7, 7)}
    assert len(pi) == SIZE * SIZE
    assert sum(pi) == pytest.approx(1.0)


def test_search_follows_a_focused_policy_prior():
    # 白在 row 7: 3,4,5,6；左端 (7,2) 已被黑堵，只剩 (7,7)。
    # 这里不要求 MCTS 自己发现，只验证“先验集中时 MCTS 会沿着先验搜”。
    position = position_with(
        [(7, 2, BLACK)] + [(7, col, WHITE) for col in range(3, 7)],
        last_move=(7, 6),
        turn=BLACK,
    )

    def focused_prior(position):
        logits = [0.0] * (SIZE * SIZE)
        logits[7 * SIZE + 7] = 5.0
        return logits, 0.0

    mcts = MCTS(focused_prior, simulations=50, rng=random.Random(2))
    move, pi = mcts.search(position, temperature=0.0)

    assert move == (7, 7)
    assert sum(pi) == pytest.approx(1.0)


def test_pi_only_contains_legal_moves():
    position = new_game()
    mcts = MCTS(uniform_evaluator, simulations=50, rng=random.Random(3))
    move, pi = mcts.search(position)

    assert len(pi) == SIZE * SIZE
    assert sum(pi) == pytest.approx(1.0)
    assert pi[move[0] * SIZE + move[1]] > 0

    for row in range(SIZE):
        for col in range(SIZE):
            if position.board[row][col] != EMPTY:
                assert pi[row * SIZE + col] == 0.0


def test_backup_flips_sign_at_each_level():
    root = Node(new_game(), prior=1.0)
    child = Node(new_game(), parent=root, prior=0.5)

    backup(child, 1.0)

    assert child.visits == 1
    assert child.value_sum == pytest.approx(1.0)
    assert root.visits == 1
    assert root.value_sum == pytest.approx(-1.0)


def test_puct_uses_parents_perspective():
    evaluator = uniform_evaluator
    mcts = MCTS(evaluator, simulations=10)
    parent = Node(new_game(), prior=1.0)
    parent.visits = 10

    # child.q 是“child 行棋方”视角：
    # A 对 child 好 = 对 parent 坏；B 对 child 坏 = 对 parent 好。
    a = Node(new_game(), parent=parent, prior=0.5)
    a.visits, a.value_sum = 5, 4.0          # q=+0.8
    b = Node(new_game(), parent=parent, prior=0.5)
    b.visits, b.value_sum = 5, -2.5         # q=-0.5

    parent.children = {(7, 7): a, (7, 8): b}
    assert mcts._select_child(parent) is b


def test_terminal_root_cannot_be_searched():
    position = position_with(
        [(7, col, BLACK) for col in range(3, 8)],
        last_move=(7, 7),
        turn=WHITE,
    )
    mcts = MCTS(uniform_evaluator, simulations=10)

    with pytest.raises(ValueError):
        mcts.search(position)
