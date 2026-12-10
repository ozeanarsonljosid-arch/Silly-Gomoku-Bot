"""S22.2b 的测试：搜索棋手（深度 1 = 贪心、护栏、参数校验、权重加载）。"""

import json
import random

import pytest

from gomoku_v2.bots.linear_search_player import LinearSearchPlayer
from gomoku_v2.core.candidates import candidates
from gomoku_v2.core.position import BLACK, WHITE
from gomoku_v2.core.rules import new_game, play
from gomoku_v2.features import FEATURE_SIZE


def default_weights():
    from gomoku_v2.rl.linear.model import DEFAULT_WEIGHTS

    return list(DEFAULT_WEIGHTS)


def a_position(plies=20, seed=3):
    rng = random.Random(seed)
    position = new_game()
    for _ in range(plies):
        options = candidates(position.board, 3)
        if not options:
            break
        position = play(position, rng.choice(options))
    return position


def test_depth_one_matches_greedy():
    position = a_position()
    player = LinearSearchPlayer(default_weights(), depth=1)

    moves = candidates(position.board, 3)
    scores = player.score_moves(position.board, position.turn, moves)
    expected = moves[max(range(len(moves)), key=lambda i: scores[i])]

    assert player.choose(position) == tuple(expected)


def test_takes_the_winning_move():
    from gomoku_v2.core.position import Position

    board = [list(row) for row in new_game().board]
    for col in (5, 6, 7, 8):
        board[7][col] = BLACK
    board[7][4] = WHITE
    board[0][0] = WHITE
    position = Position(board=tuple(tuple(r) for r in board), turn=BLACK, last_move=(0, 0))

    player = LinearSearchPlayer(default_weights(), depth=2)
    assert player.choose(position) in {(7, 9)}


def test_blocks_an_immediate_five():
    from gomoku_v2.core.position import Position

    board = [list(row) for row in new_game().board]
    for col in (5, 6, 7, 8):
        board[7][col] = WHITE
    board[7][4] = BLACK
    board[0][0] = BLACK
    position = Position(board=tuple(tuple(r) for r in board), turn=BLACK, last_move=(0, 0))

    player = LinearSearchPlayer(default_weights(), depth=2)
    assert player.choose(position) in {(7, 9)}


def test_loads_weights_from_json(tmp_path=None):
    # 不用 tmp_path（某些环境禁写临时目录），写进仓库内 runs/_test
    from pathlib import Path
    import shutil
    import uuid

    root = Path(__file__).resolve().parents[1] / "runs" / "_test" / uuid.uuid4().hex
    root.mkdir(parents=True)
    try:
        path = root / "weights.json"
        path.write_text(json.dumps({"weights": default_weights()}), encoding="utf-8")
        player = LinearSearchPlayer(str(path), depth=1)
        assert len(player.weights) == FEATURE_SIZE
    finally:
        shutil.rmtree(root, ignore_errors=True)


@pytest.mark.parametrize("kwargs", [{"depth": 0}, {"top_k": 0}])
def test_bad_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        LinearSearchPlayer(default_weights(), **kwargs)


def test_missing_weights_are_rejected():
    with pytest.raises(ValueError):
        LinearSearchPlayer(None)


def test_wrong_weight_length_is_rejected():
    with pytest.raises(ValueError):
        LinearSearchPlayer([1.0, 2.0])

def test_depth_two_blocks_an_open_three():
    """白棋活三（row 7: 6,7,8），黑必须堵两端之一。

    这个用例专门防"叶子只看自己进攻"的退化：
    不带防守项/不把对方威胁放进候选时，深度 2 会跑去下别处。
    """
    from gomoku_v2.core.position import Position

    board = [list(row) for row in new_game().board]
    for col in (6, 7, 8):
        board[7][col] = WHITE
    board[0][0] = BLACK
    position = Position(board=tuple(tuple(r) for r in board), turn=BLACK, last_move=(0, 0))

    player = LinearSearchPlayer(default_weights(), depth=2)
    assert player.choose(position) in {(7, 5), (7, 9)}
