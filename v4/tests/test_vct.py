"""最小版 VCT 测试：已知双威胁、空棋盘不误报。"""

from __future__ import annotations

from ozean_v4.env.board import new_game, play
from ozean_v4.vct import double_threats, vct_move


# s800 对 v3 第 1 局：前 24 手之后，轮到 s800（黑）走。
# 此时 v3 的 (6,7) 会同时做四 (6,8) + 活三 (5,8)。
S800_V3_PREFIX = [
    (9, 8), (7, 9), (8, 10), (8, 8), (9, 7), (9, 9),
    (7, 7), (8, 9), (6, 9), (8, 7), (8, 6), (11, 9),
    (10, 9), (9, 5), (7, 5), (6, 4), (7, 4), (7, 6),
    (8, 4), (6, 6), (8, 3), (6, 5), (6, 3), (8, 5),
]


def test_vct_finds_the_four_plus_open_three_threat():
    position = new_game()
    for move in S800_V3_PREFIX:
        position = play(position, move)

    threats = double_threats(position, 2)
    assert (6, 7) in {item["move"] for item in threats}

    # s800 应该提前占掉 (6,7)，而不是实战的 (5,4)。
    assert vct_move(position) == (6, 7)


def test_vct_does_not_claim_empty_board():
    assert vct_move(new_game()) is None
