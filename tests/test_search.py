"""搜索测试：三件事必须成立。

1. 空盘时下天元（不是乱下）
2. 能一步赢的时候，一定去赢
3. 对方四连的时候，一定去堵 —— 哪怕它堵不完
4. alpha-beta 剪枝不能改变结果：必须和不剪枝一模一样
"""

import random

from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE, Game
from gomoku_dp.search import Searcher, candidates


def blank():
    return Game()


def test_empty_board_plays_the_centre():
    result = Searcher(depth=2).choose(blank())
    assert (result["row"], result["col"]) == (7, 7)


def test_takes_the_winning_move():
    game = blank()
    for col in range(5, 9):          # 黑棋四连，两端空着
        game.board[7][col] = BLACK
    game.turn = BLACK

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) in [(7, 4), (7, 9)]


def test_blocks_the_only_winning_point():
    """黑棋冲四，左边被白子堵死，只剩右边一个点 —— 白棋必须去堵。"""
    game = blank()
    for col in range(5, 9):
        game.board[7][col] = BLACK
    game.board[7][4] = WHITE
    game.turn = WHITE

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) == (7, 9)


def test_candidates_are_empty_cells():
    game = blank()
    game.play(7, 7)
    for row, col in candidates(game.board):
        assert game.board[row][col] == EMPTY


def test_pruning_does_not_change_the_result():
    """对拍：同一个局面，剪枝和不剪枝给出的分数必须相同。"""
    rng = random.Random(11)
    positions = []

    for _ in range(2):
        game = blank()
        for _ in range(6):
            game.play(*rng.choice(game.legal_moves()))
        positions.append(game)

    for game in positions:
        pruned = Searcher(depth=2, use_pruning=True).choose(game)
        plain = Searcher(depth=2, use_pruning=False).choose(game)
        assert pruned["score"] == plain["score"], "剪枝改变了结果，说明剪枝写错了"
        assert (pruned["row"], pruned["col"]) == (plain["row"], plain["col"])


def test_nodes_and_cutoffs_are_counted():
    game = blank()
    result = Searcher(depth=2).choose(game)
    assert result["nodes"] > 1
    assert result["cutoffs"] >= 0

def test_blocks_an_open_three():
    """白棋活三（两端都空），黑棋必须去堵一头，否则白棋下一步成活四。"""
    game = blank()
    for col in range(5, 8):
        game.board[7][col] = WHITE
    game.turn = BLACK

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) in [(7, 4), (7, 8)]
