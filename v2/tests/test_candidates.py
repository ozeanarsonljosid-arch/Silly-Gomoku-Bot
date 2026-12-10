"""S21.2e 的测试：位棋盘候选与朴素遍历等价、开局受限、半径单调。"""

import random

from gomoku_v2.core.candidates import CENTER_OPENING, candidates
from gomoku_v2.core.rules import empty_board, legal_moves, new_game, play


def naive_candidates(board, radius):
    stones = [(r, c) for r in range(15) for c in range(15) if board[r][c] != 0]
    if not stones:
        return list(CENTER_OPENING)
    result = []
    for row in range(15):
        for col in range(15):
            if board[row][col] != 0:
                continue
            if any(abs(row - r) <= radius and abs(col - c) <= radius for r, c in stones):
                result.append((row, col))
    return result


def random_board(rng, stones):
    board = [[0] * 15 for _ in range(15)]
    cells = [(r, c) for r in range(15) for c in range(15)]
    rng.shuffle(cells)
    for r, c in cells[:stones]:
        board[r][c] = 1 if rng.random() < 0.5 else 2
    return board


def test_empty_board_uses_the_centre_opening():
    assert candidates(empty_board()) == list(CENTER_OPENING)


def test_bitboard_matches_the_naive_scan():
    rng = random.Random(7)
    for stones in (1, 5, 20, 60):
        board = random_board(rng, stones)
        for radius in (1, 2, 3):
            assert sorted(candidates(board, radius)) == sorted(naive_candidates(board, radius))


def test_radius_is_monotone():
    board = random_board(random.Random(3), 30)

    small = set(candidates(board, 1))
    medium = set(candidates(board, 2))
    large = set(candidates(board, 3))

    assert small <= medium <= large


def test_candidates_never_include_occupied_cells():
    rng = random.Random(9)
    position = new_game()
    for _ in range(40):
        moves = legal_moves(position)
        if not moves:
            break
        for move in candidates(position.board, 2):
            assert position.board[move[0]][move[1]] == 0
        position = play(position, rng.choice(moves))


def test_board_masks_are_consistent():
    rng = random.Random(11)
    board = random_board(rng, 25)

    from gomoku_v2.core.candidates import board_masks

    occupied, stones = board_masks(board)

    assert occupied == stones
    assert bin(occupied).count("1") == 25
