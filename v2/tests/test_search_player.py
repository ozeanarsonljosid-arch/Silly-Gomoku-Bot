"""S12 的测试：包出来的玩家要给合法点，而且该赢就赢、该堵就堵。"""

import time

from gomoku_v2.bots.search_player import SearchPlayer
from gomoku_v2.core.position import BLACK, EMPTY, WHITE
from gomoku_v2.core.rules import new_game, play


def make_player(depth: int = 2):
    # 不用时间限制，测试结果稳定
    return SearchPlayer(time_limit_ms=None, depth=depth)


def test_returns_a_legal_point_on_an_empty_board():
    player = make_player()
    position = new_game()

    row, col = player.choose(position)

    assert 0 <= row < 15 and 0 <= col < 15
    assert position.board[row][col] == EMPTY


def test_takes_the_winning_point():
    position = new_game()
    for col in range(4):
        position = play(position, (7, col))      # 黑：7,0~7,3
        position = play(position, (9, col))      # 白：9,0~9,3
    # 现在轮到黑，7,4 就是成五点
    row, col = make_player(depth=2).choose(position)

    assert (row, col) == (7, 4)      # 自己先成五，优先于堵


def test_blocks_the_opponent_five():
    position = new_game()
    # 白在顶行连成四子（0,0~0,3），黑散在底行且**不能连成五**
    position = play(position, (14, 14))          # 黑
    for col in range(4):
        position = play(position, (0, col))      # 白
        if col < 3:
            position = play(position, (14, 12 - 2 * col))   # 黑：14,12 / 14,10 / 14,8
    # 现在轮到黑，白下一步 0,4 就成五 → 黑必须堵
    row, col = make_player(depth=2).choose(position)

    assert (row, col) == (0, 4)


def test_respects_the_time_limit():
    player = SearchPlayer(time_limit_ms=200, depth=2, max_depth=4)
    position = new_game()

    started = time.perf_counter()
    player.choose(position)
    elapsed = time.perf_counter() - started

    assert elapsed < 2.0
