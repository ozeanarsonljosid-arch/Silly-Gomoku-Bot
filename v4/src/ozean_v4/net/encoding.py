"""网络输入编码：棋盘 → 3 × 15 × 15 的张量。

三个平面：
  0：黑子（有=1）
  1：白子（有=1）
  2：轮次（黑走=全 1，白走=全 0）
"""

import torch

from ozean_v4.env.board import BLACK, SIZE, WHITE


def encode(position) -> torch.Tensor:
    """把一个 Position 编码成 (3, 15, 15) 的 float32 张量。"""
    planes = torch.zeros((3, SIZE, SIZE), dtype=torch.float32)

    for row in range(SIZE):
        for col in range(SIZE):
            player = position.board[row][col]
            if player == BLACK:
                planes[0, row, col] = 1.0
            elif player == WHITE:
                planes[1, row, col] = 1.0

    if position.turn == BLACK:
        planes[2].fill_(1.0)

    return planes


def encode_batch(positions) -> torch.Tensor:
    """把多个 Position 编码成 (N, 3, 15, 15)。"""
    if not positions:
        raise ValueError("positions 不能为空")
    return torch.stack([encode(position) for position in positions])
