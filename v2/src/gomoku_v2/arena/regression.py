"""回归棋谱：读局面文件 → 让某个玩家作答 → 比对期望着法。

纯逻辑，不碰命令行，方便测试与复用。
"""

import json
from dataclasses import dataclass
from pathlib import Path

from gomoku_v2.core.position import Position
from gomoku_v2.core.rules import empty_board

SIZE = 15


@dataclass
class Case:
    id: str
    kind: str
    why: str
    turn: int
    last: tuple
    stones: list
    expect: list


def load_cases(path: Path | str) -> list[Case]:
    """读 JSONL，每行一个局面。"""
    cases = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cases.append(Case(
            id=row["id"], kind=row["kind"], why=row["why"],
            turn=row["turn"], last=tuple(row["last"]),
            stones=row["stones"], expect=row["expect"],
        ))
    return cases


def build_position(case: Case) -> Position:
    """把 Case 摆成 v2 的 Position。"""
    board = [list(row) for row in empty_board()]
    for row, col, value in case.stones:
        board[row][col] = value
    return Position(
        board=tuple(tuple(r) for r in board),
        turn=case.turn,
        last_move=tuple(case.last) if case.last else None,
    )


@dataclass
class Outcome:
    case_id: str
    ok: bool
    expected: list
    actual: tuple
    why: str


def check(cases: list[Case], player) -> list[Outcome]:
    """让 player 逐个作答，返回结果清单。"""
    outcomes = []
    for case in cases:
        actual = player.choose(build_position(case))
        ok = list(actual) in [list(m) for m in case.expect]
        outcomes.append(Outcome(case.id, ok, case.expect, actual, case.why))
    return outcomes


def summary(outcomes: list[Outcome]) -> str:
    """排成给人看的几行。"""
    passed = sum(1 for item in outcomes if item.ok)
    lines = [f"通过 {passed} / {len(outcomes)}"]
    for item in outcomes:
        if item.ok:
            continue
        lines.append(
            f"  失败 {item.case_id}: 期望 {item.expected} 实际 {list(item.actual)}"
            f"  （{item.why}）"
        )
    return "\n".join(lines)
