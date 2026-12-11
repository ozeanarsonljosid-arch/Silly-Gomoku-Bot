"""api/schemas.py —— 请求 / 响应格式。

唯一职责：把 JSON 翻译成 v3 的对象，把对象翻译回 JSON。
"""

from gomoku3.env.board import BLACK, WHITE, Position, describe


def _board_from_json(board):
    if not isinstance(board, list) or len(board) != 15:
        raise ValueError("board 必须是 15×15 数组")
    rows = []
    for line in board:
        if not isinstance(line, list) or len(line) != 15:
            raise ValueError("board 必须是 15×15 数组")
        row = []
        for cell in line:
            if cell not in (0, 1, 2):
                raise ValueError("board 的格子必须是 0/1/2")
            row.append(int(cell))
        rows.append(tuple(row))
    return tuple(rows)


def parse_position(body: dict) -> Position:
    """board + turn（+ last_move 可选）→ Position。"""
    if not isinstance(body, dict):
        raise ValueError("请求体必须是 JSON 对象")
    board = _board_from_json(body.get("board"))
    turn = body.get("turn")
    if turn not in (BLACK, WHITE):
        raise ValueError("turn 必须是 1 或 2")
    last = body.get("last_move")
    last_move = tuple(last) if last else None
    return Position(board=board, turn=turn, last_move=last_move)


def parse_move(body: dict) -> tuple[int, int]:
    move = body.get("move")
    if not isinstance(move, (list, tuple)) or len(move) != 2:
        raise ValueError("move 必须是 [row, col]")
    row, col = int(move[0]), int(move[1])
    if not (0 <= row < 15 and 0 <= col < 15):
        raise ValueError("move 越界")
    return row, col


def dump_state(position: Position, **extra) -> dict:
    """describe(position) + 额外字段。"""
    data = describe(position)
    data.update(extra)
    return data
