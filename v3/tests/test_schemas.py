"""api/schemas.py 的测试：board/turn/move 的解析与校验。"""

import pytest

from gomoku3.api.schemas import dump_state, parse_move, parse_position
from gomoku3.env.board import BLACK, WHITE, new_game


def empty_body():
    board = [[0] * 15 for _ in range(15)]
    return {"board": board, "turn": BLACK}


def test_parse_position_accepts_a_legal_board():
    position = parse_position(empty_body())
    assert position.turn == BLACK
    assert len(position.board) == 15


def test_parse_position_rejects_bad_turn_and_shape():
    body = empty_body()
    body["turn"] = 3
    with pytest.raises(ValueError):
        parse_position(body)

    body = empty_body()
    body["board"] = [[0] * 14 for _ in range(15)]
    with pytest.raises(ValueError):
        parse_position(body)

    body = empty_body()
    body["board"][0][0] = 5
    with pytest.raises(ValueError):
        parse_position(body)


def test_parse_move_validates_bounds():
    assert parse_move({"move": [7, 8]}) == (7, 8)
    with pytest.raises(ValueError):
        parse_move({"move": [15, 0]})
    with pytest.raises(ValueError):
        parse_move({"move": [1]})


def test_dump_state_has_the_frontend_fields():
    data = dump_state(new_game(), human_move=[7, 7])
    assert data["status"] == "playing"
    assert data["turn"] == BLACK
    assert data["human_move"] == [7, 7]
