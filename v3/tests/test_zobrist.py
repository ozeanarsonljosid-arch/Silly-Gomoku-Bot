"""engine/zobrist.py 的测试：可逆、同局面同哈希、换手变化。"""

from gomoku3.engine import zobrist
from gomoku3.env.board import BLACK, WHITE, new_game, play


def test_toggle_is_reversible():
    zobrist.init_table(seed=1)
    board = new_game().board
    h = zobrist.board_hash(board, BLACK)
    once = zobrist.toggle(h, 7, 7, BLACK)
    assert zobrist.toggle(once, 7, 7, BLACK) == h


def test_same_board_same_hash():
    zobrist.init_table(seed=2)
    board = [list(row) for row in new_game().board]
    board[7][7] = BLACK
    board[7][8] = WHITE
    same = [list(row) for row in board]
    assert zobrist.board_hash(board, BLACK) == zobrist.board_hash(same, BLACK)
    assert zobrist.board_hash(board, BLACK) != zobrist.board_hash(board, WHITE)


def test_incremental_hash_matches_full_scan():
    zobrist.init_table(seed=3)
    position = new_game()
    h = zobrist.board_hash(position.board, BLACK)
    for move in [(7, 7), (7, 8), (8, 8)]:
        h = zobrist.switch_turn(zobrist.toggle(h, move[0], move[1], position.turn))
        position = play(position, move)
    assert h == zobrist.board_hash(position.board, position.turn)
