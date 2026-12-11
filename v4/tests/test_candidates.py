"""env/candidates.py 的测试：位棋盘与朴素遍历等价、开局、半径单调。"""

import random

from ozean_v4.env.board import EMPTY, SIZE, empty_board, legal_moves, new_game, play
from ozean_v4.env.candidates import CENTER_OPENING, board_masks, candidates


def naive_candidates(board, radius):
    stones = [(r, c) for r in range(SIZE) for c in range(SIZE) if board[r][c] != EMPTY]
    if not stones:
        return list(CENTER_OPENING)
    result = []
    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] != EMPTY:
                continue
            if any(abs(row - r) <= radius and abs(col - c) <= radius for r, c in stones):
                result.append((row, col))
    return result


def random_board(rng, stones):
    board = [[EMPTY] * SIZE for _ in range(SIZE)]
    cells = [(r, c) for r in range(SIZE) for c in range(SIZE)]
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
    assert set(candidates(board, 1)) <= set(candidates(board, 2)) <= set(candidates(board, 3))


def test_candidates_never_include_occupied_cells():
    rng = random.Random(9)
    position = new_game()
    for _ in range(30):
        moves = legal_moves(position)
        if not moves:
            break
        for move in candidates(position.board, 2):
            assert position.board[move[0]][move[1]] == EMPTY
        position = play(position, rng.choice(moves))


def test_board_masks_are_consistent():
    board = random_board(random.Random(11), 25)
    occupied, stones = board_masks(board)
    assert occupied == stones
    assert bin(occupied).count("1") == 25
