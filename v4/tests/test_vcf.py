"""VCF 战术求解器测试。"""

from ozean_v4.env.board import BLACK, WHITE, Position, empty_board, new_game
from ozean_v4.players import MCTSPlayer
from ozean_v4.vcf import four_moves, vcf_move


def _position(stones, turn):
    board = [list(row) for row in empty_board()]
    for row, col, player in stones:
        board[row][col] = player
    return Position(
        board=tuple(tuple(row) for row in board),
        turn=turn,
        last_move=stones[-1][:2] if stones else None,
    )


def test_four_moves_finds_extension():
    position = _position(
        [(7, 2, WHITE), (7, 3, BLACK), (7, 4, BLACK), (7, 5, BLACK)],
        BLACK,
    )
    moves = {move for move, wins in four_moves(position, BLACK)}

    assert (7, 6) in moves
    assert (7, 7) in moves


def test_vcf_finds_immediate_win():
    position = _position(
        [(7, 3, BLACK), (7, 4, BLACK), (7, 5, BLACK), (7, 6, BLACK)],
        BLACK,
    )

    move = vcf_move(position)

    assert move in {(7, 2), (7, 7)}


def test_vcf_does_not_claim_a_single_four():
    # 黑只有一个单四：白堵住后就没有后续 VCF，不能误报必胜。
    position = _position(
        [(7, 2, WHITE), (7, 3, BLACK), (7, 4, BLACK), (7, 5, BLACK)],
        BLACK,
    )

    assert vcf_move(position) is None


def test_vcf_empty_board_is_none():
    assert vcf_move(new_game()) is None


class RaisingEvaluator:
    def evaluate(self, position):
        raise AssertionError("VCF 命中时不应该调用网络")


def test_mcts_player_uses_vcf_before_network():
    position = _position(
        [(7, 3, BLACK), (7, 4, BLACK), (7, 5, BLACK), (7, 6, BLACK)],
        BLACK,
    )
    player = MCTSPlayer(
        RaisingEvaluator(),
        simulations=1,
        use_guard=False,
        use_vcf=True,
    )

    move = player.choose(position)

    assert move in {(7, 2), (7, 7)}
