"""encoding.py 的测试：平面数量、黑白位置、轮次平面、批次形状。"""

import torch

from ozean_v4.env.board import BLACK, SIZE, WHITE, new_game, play
from ozean_v4.net.encoding import encode, encode_batch


def test_empty_board_has_three_binary_planes():
    tensor = encode(new_game())

    assert tensor.shape == (3, SIZE, SIZE)
    assert tensor.dtype == torch.float32
    assert torch.count_nonzero(tensor[0]) == 0
    assert torch.count_nonzero(tensor[1]) == 0
    assert torch.all(tensor[2] == 1.0)          # 黑先


def test_black_stone_goes_to_plane_zero_and_turn_flips():
    position = play(new_game(), (7, 7))
    tensor = encode(position)

    assert tensor[0, 7, 7] == 1.0
    assert tensor[1, 7, 7] == 0.0
    assert torch.all(tensor[2] == 0.0)          # 轮到白


def test_white_stone_goes_to_plane_one():
    position = play(play(new_game(), (7, 7)), (8, 8))
    tensor = encode(position)

    assert tensor[0, 7, 7] == 1.0
    assert tensor[1, 8, 8] == 1.0
    assert tensor[0, 8, 8] == 0.0
    assert torch.all(tensor[2] == 1.0)          # 又轮到黑


def test_batch_shape():
    positions = [new_game(), play(new_game(), (7, 7))]
    batch = encode_batch(positions)

    assert batch.shape == (2, 3, SIZE, SIZE)
