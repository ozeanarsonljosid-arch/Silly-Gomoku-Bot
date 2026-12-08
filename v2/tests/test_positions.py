"""S14.1 的测试：棋谱文件格式与语义都要自检通过。

注意：这里只验证"局面自身说得通"，不验证引擎选点 —— 那是 S15 的事。
"""

import json
from pathlib import Path

from gomoku_v2.core.position import EMPTY, Position
from gomoku_v2.core.result import winner
from gomoku_v2.core.rules import empty_board

POSITIONS = Path(__file__).with_name("positions.jsonl")


def load_rows():
    lines = POSITIONS.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def build(row):
    board = [list(r) for r in empty_board()]
    for r, c, value in row["stones"]:
        board[r][c] = value
    return tuple(tuple(r) for r in board)


def test_file_is_not_empty_and_ids_are_unique():
    rows = load_rows()
    ids = [row["id"] for row in rows]

    assert len(rows) >= 5
    assert len(ids) == len(set(ids))


def test_every_row_has_the_required_fields():
    for row in load_rows():
        assert {"id", "kind", "why", "turn", "stones", "expect"} <= set(row)
        assert row["kind"] in {"must_win", "must_block", "must_choose"}
        assert row["why"].strip()
        assert row["expect"]


def test_stone_counts_match_the_turn():
    for row in load_rows():
        board = build(row)
        black = sum(1 for line in board for v in line if v == 1)
        white = sum(1 for line in board for v in line if v == 2)
        expected_black = white if row["turn"] == 1 else white + 1

        assert black == expected_black, row["id"]


def test_expected_points_are_empty_and_legal():
    for row in load_rows():
        board = build(row)
        for r, c in row["expect"]:
            assert board[r][c] == EMPTY, f"{row['id']} 的期望点 {r},{c} 不是空位"


def test_must_win_positions_really_win():
    for row in load_rows():
        if row["kind"] != "must_win":
            continue
        board = [list(line) for line in build(row)]
        r, c = row["expect"][0]
        board[r][c] = row["turn"]

        assert winner(Position(board=tuple(tuple(x) for x in board),
                               turn=3 - row["turn"], last_move=(r, c))) == row["turn"]


def test_must_block_positions_really_threaten():
    for row in load_rows():
        if row["kind"] != "must_block":
            continue
        board = [list(line) for line in build(row)]
        r, c = row["expect"][0]
        board[r][c] = 3 - row["turn"]        # 假设对手走这里

        assert winner(Position(board=tuple(tuple(x) for x in board),
                               turn=row["turn"], last_move=(r, c))) == 3 - row["turn"]
