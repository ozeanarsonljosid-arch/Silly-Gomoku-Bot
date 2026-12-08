"""S15 的测试：用假玩家验证"通过/失败"判定，不依赖真引擎。"""

from pathlib import Path

from gomoku_v2.arena.regression import (
    Case,
    build_position,
    check,
    load_cases,
    summary,
)
from gomoku_v2.core.position import BLACK

POSITIONS = Path(__file__).with_name("positions.jsonl")


class FixedPlayer:
    """永远返回同一个着法，用来隔离引擎。"""

    def __init__(self, move):
        self.move = move

    def choose(self, position):
        return self.move


def test_load_cases_reads_all_twenty():
    cases = load_cases(POSITIONS)

    assert len(cases) == 20
    assert all(case.id and case.why for case in cases)


def test_build_position_places_the_stones():
    case = Case(id="x", kind="must_win", why="测试", turn=BLACK,
                last=(0, 0), stones=[[7, 7, 1]], expect=[[7, 8]])

    position = build_position(case)

    assert position.board[7][7] == BLACK
    assert position.turn == BLACK
    assert position.last_move == (0, 0)


def test_check_marks_correct_and_wrong():
    cases = load_cases(POSITIONS)

    good = check(cases[:1], FixedPlayer(tuple(cases[0].expect[0])))
    bad = check(cases[:1], FixedPlayer((0, 0)))

    assert good[0].ok is True
    assert bad[0].ok is False


def test_summary_reports_counts_and_failures():
    by_id = {case.id: case for case in load_cases(POSITIONS)}
    targets = [by_id["win-row"], by_id["block-row"]]      # 两者答案不同
    outcomes = check(targets, FixedPlayer(tuple(by_id["win-row"].expect[0])))

    text = summary(outcomes)

    assert text.startswith("通过 1 / 2")
    assert "失败" in text
