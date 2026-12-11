"""固定战术测试集：用一组小局面检查“会不会下关键的棋”。

为什么需要：
  对随机玩家的胜率会饱和（护栏 + 一点搜索就能 4-0），
  无法区分“训练前后”或“模拟数多少”的差别。
  战术题是更细的尺子：看它在关键局面选不选得对。

测试集只检查“选择”，不检查整局胜负：
  · 立刻成五；
  · 必须堵五；
  · 必须防活三；
  · 自己活三要做活四；
  · 能赢时不要只顾着堵。

注意：
  这些是“最小战术”，不是完整棋力；
  通过率高不代表整体强，但能暴露明显退步。
"""

from __future__ import annotations

from dataclasses import dataclass

from ozean_v4.env.board import BLACK, WHITE, Position, empty_board


@dataclass(frozen=True)
class TacticalCase:
    """一道战术题。

    name     : 题名；
    category : win / block_five / block_three / make_four；
    position : 做题时的局面；
    expected : 可接受的落点集合；
    note     : 人话说明。
    """

    name: str
    category: str
    position: Position
    expected: frozenset[tuple]
    note: str


def _position(stones, turn, last_move) -> Position:
    """用 (row, col, player) 列表拼一个局面。"""
    board = [list(line) for line in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(
        board=tuple(tuple(line) for line in board),
        turn=turn,
        last_move=last_move,
    )


def build_cases() -> list[TacticalCase]:
    """构造固定战术题；顺序固定，便于比较。"""
    return [
        TacticalCase(
            name="win_row",
            category="win",
            position=_position(
                [(7, col, BLACK) for col in range(3, 7)],
                turn=BLACK,
                last_move=(7, 6),
            ),
            expected=frozenset({(7, 2), (7, 7)}),
            note="黑四连，轮到黑：立刻成五。",
        ),
        TacticalCase(
            name="win_diagonal",
            category="win",
            position=_position(
                [(5, 5, BLACK), (6, 6, BLACK), (7, 7, BLACK), (8, 8, BLACK)],
                turn=BLACK,
                last_move=(8, 8),
            ),
            expected=frozenset({(4, 4), (9, 9)}),
            note="黑斜四连，轮到黑：立刻成五。",
        ),
        TacticalCase(
            name="block_five_row",
            category="block_five",
            position=_position(
                [(7, 2, BLACK)] + [(7, col, WHITE) for col in range(3, 7)],
                turn=BLACK,
                last_move=(7, 6),
            ),
            expected=frozenset({(7, 7)}),
            note="白四连，左端已堵，只剩 (7,7)：必须堵。",
        ),
        TacticalCase(
            name="block_five_diagonal",
            category="block_five",
            position=_position(
                [(4, 4, BLACK)]
                + [(5, 5, WHITE), (6, 6, WHITE), (7, 7, WHITE), (8, 8, WHITE)],
                turn=BLACK,
                last_move=(8, 8),
            ),
            expected=frozenset({(9, 9)}),
            note="白斜四连，左端已堵，只剩 (9,9)：必须堵。",
        ),
        TacticalCase(
            name="block_open_three_row",
            category="block_three",
            position=_position(
                [(7, 5, WHITE), (7, 6, WHITE), (7, 7, WHITE)],
                turn=BLACK,
                last_move=(7, 7),
            ),
            expected=frozenset({(7, 4), (7, 8)}),
            note="白活三，轮到黑：应堵一端，不能不管。",
        ),
        TacticalCase(
            name="block_open_three_diagonal",
            category="block_three",
            position=_position(
                [(5, 5, WHITE), (6, 6, WHITE), (7, 7, WHITE)],
                turn=BLACK,
                last_move=(7, 7),
            ),
            expected=frozenset({(4, 4), (8, 8)}),
            note="白斜活三，轮到黑：应堵一端。",
        ),
        TacticalCase(
            name="make_open_four_row",
            category="make_four",
            position=_position(
                [(7, 5, BLACK), (7, 6, BLACK), (7, 7, BLACK)],
                turn=BLACK,
                last_move=(7, 7),
            ),
            expected=frozenset({(7, 4), (7, 8)}),
            note="黑活三，轮到黑：应做活四，逼白堵。",
        ),
        TacticalCase(
            name="win_over_block",
            category="win",
            position=_position(
                [(7, col, BLACK) for col in range(3, 7)]
                + [(9, 2, BLACK)]
                + [(9, col, WHITE) for col in range(3, 7)],
                turn=BLACK,
                last_move=(9, 6),
            ),
            expected=frozenset({(7, 2), (7, 7)}),
            note="自己四连，对手也四连：能赢先赢，不要只顾着堵。",
        ),
    ]


def evaluate_tactics(player, cases: list[TacticalCase] | None = None) -> dict:
    """让一个玩家做完全部战术题。

    参数：
      player : 需要有 choose(position) 方法；
      cases  : 默认 build_cases()。

    返回：
      {
        "total": 8,
        "passed": 5,
        "pass_rate": 0.625,
        "by_category": {...},
        "failures": [...]
      }
    """
    cases = cases or build_cases()
    passed = 0
    by_category: dict[str, list[int]] = {}
    failures = []

    for case in cases:
        by_category.setdefault(case.category, [0, 0])
        by_category[case.category][1] += 1

        move = player.choose(case.position)
        if tuple(move) in case.expected:
            passed += 1
            by_category[case.category][0] += 1
        else:
            failures.append({
                "name": case.name,
                "move": list(move),
                "expected": [list(move) for move in sorted(case.expected)],
            })

    return {
        "total": len(cases),
        "passed": passed,
        "pass_rate": passed / len(cases),
        "by_category": {
            category: {"passed": counts[0], "total": counts[1]}
            for category, counts in by_category.items()
        },
        "failures": failures,
    }
