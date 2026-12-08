"""S11 的测试：转换后棋盘、轮次、状态都要和 Position 一致。"""

from gomoku_v2.bots.v1_bridge import status_of, to_v1
from gomoku_v2.core.position import BLACK, SIZE, WHITE
from gomoku_v2.core.rules import new_game, play


def test_empty_position_maps_to_an_empty_v1_game():
    game = to_v1(new_game())

    assert len(game.board) == SIZE
    assert all(cell == 0 for row in game.board for cell in row)
    assert game.turn == BLACK
    assert game.status == "playing"


def test_stones_and_turn_survive_the_conversion():
    position = play(play(new_game(), (7, 7)), (7, 8))
    game = to_v1(position)

    assert game.board[7][7] == BLACK
    assert game.board[7][8] == WHITE
    assert game.turn == position.turn
    assert game.hash != 0            # 哈希已按棋盘重算


def test_winner_is_translated_to_v1_status():
    position = new_game()
    for col in range(4):
        position = play(position, (7, col))          # 黑
        position = play(position, (9, col))          # 白
    position = play(position, (7, 4))                # 黑连成五

    assert status_of(position) == "black_win"
    assert to_v1(position).status == "black_win"
