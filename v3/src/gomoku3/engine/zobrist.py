"""engine/zobrist.py —— Zobrist 哈希：给"局面"一个 64 位指纹。

为什么需要（S22.3）：
    搜索深度到 5 时，同一局面会通过不同走子顺序到达很多次。
    置换表（transposition table）把"算过的局面"存起来，
    命中就直接用，能把节点数砍掉一大半。

做法（与 v1 相同的思路，数值独立生成）：
    · 每个 (格子, 颜色) 预先生成一个 64 位随机数
    · 局面哈希 = 所有棋子对应随机数的按位异或
    · 落子 / 悔子只需再异或一次（O(1)）

为什么异或就够：
    x ^ x = 0，所以"同一格同色异或两次"等于没异或，
    正好对应"落子再提子"。

注意：
    哈希相等只代表"大概率"同一局面（64 位碰撞概率极低）。
    置换表命中后仍要用 best_move 校验合法性，避免碰撞导致越界。
"""

import random

from gomoku3.env.board import BLACK, SIZE, WHITE

CELLS = SIZE * SIZE

# 棋盘哈希表：{(row, col, color): 64 位整数}
ZOBRIST = {}

# 轮到谁也是局面的一部分（同样的子、不同行棋方 = 不同局面）
TURN_KEYS = {BLACK: 0, WHITE: 0}


def init_table(seed: int = 20261210) -> None:
    """（重新）生成随机数表；测试可传固定种子。"""
    rng = random.Random(seed)
    ZOBRIST.clear()
    for row in range(SIZE):
        for col in range(SIZE):
            ZOBRIST[(row, col, BLACK)] = rng.getrandbits(64)
            ZOBRIST[(row, col, WHITE)] = rng.getrandbits(64)
    TURN_KEYS[BLACK] = rng.getrandbits(64)
    TURN_KEYS[WHITE] = rng.getrandbits(64)


def board_hash(board, turn: int = BLACK) -> int:
    """整盘棋的哈希（含行棋方）。"""
    h = TURN_KEYS[turn]
    for row in range(SIZE):
        line = board[row]
        for col in range(SIZE):
            color = line[col]
            if color:
                h ^= ZOBRIST[(row, col, color)]
    return h


def toggle(h: int, row: int, col: int, color: int) -> int:
    """在哈希 h 上"落子/提子"某一格（异或即可，可逆）。"""
    return h ^ ZOBRIST[(row, col, color)]


def switch_turn(h: int) -> int:
    """换手：把行棋方的随机数异或掉，换成另一方。"""
    return h ^ TURN_KEYS[BLACK] ^ TURN_KEYS[WHITE]


init_table()
