"""前置 1 的测试：局面能变成前端可用的字典。"""

from gomoku_v2.core.position import BLACK, EMPTY, SIZE, WHITE, Position
from gomoku_v2.core.rules import empty_board, new_game, play
from gomoku_v2.core.view import describe


def test_describe_has_the_keys_the_frontend_needs():
    data = describe(new_game())

    assert set(data) == {"board", "turn", "last_move", "status", "winner"}
    assert data["turn"] == BLACK
    assert data["status"] == "playing"
    assert data["winner"] is None
    assert data["last_move"] is None


def test_describe_board_is_a_list_of_lists():
    data = describe(new_game())

    assert isinstance(data["board"], list)
    assert len(data["board"]) == SIZE
    assert isinstance(data["board"][0], list)
    assert all(cell == EMPTY for row in data["board"] for cell in row)


def test_describe_reports_a_winning_position():
    board = [list(row) for row in empty_board()]
    for col in range(3, 8):
        board[7][col] = BLACK
    position = Position(board=tuple(tuple(r) for r in board), turn=WHITE, last_move=(7, 7))

    data = describe(position)

    assert data["status"] == "black_win"
    assert data["winner"] == BLACK
    assert data["last_move"] == [7, 7]


def test_describe_follows_the_turn_after_a_move():
    data = describe(play(new_game(), (7, 7)))

    assert data["turn"] == WHITE
    assert data["last_move"] == [7, 7]
