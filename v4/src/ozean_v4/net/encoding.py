"""网络输入编码：棋盘 → 3 × 15 × 15 的 float32 张量。

为什么需要编码：
  神经网络只认识“数”，不认识 Position 对象；
  所以先把局面拍成 3 张 15×15 的图，再送进卷积。

三个平面的含义（固定顺序，训练/推理必须一致）：
  平面 0：黑子，有黑子=1，否则=0
  平面 1：白子，有白子=1，否则=0
  平面 2：轮次，黑走=全 1，白走=全 0

为什么用“黑/白/轮次”，而不是“我方/对方/轮次”：
  黑/白是绝对颜色，不会因为轮到谁而改变；
  轮次平面告诉网络“现在谁在走”，
  网络自己就能推出“轮到我的是黑还是白”，
  不需要在编码时替它做相对视角的转换。
"""

import torch

from ozean_v4.env.board import BLACK, SIZE, WHITE


def encode(position) -> torch.Tensor:
    """把一个 Position 编码成 (3, 15, 15) 的 float32 张量。

    参数：
      position : 规则层的 Position（board / turn / last_move）。

    返回：
      torch.Tensor，shape=(3, 15, 15)，dtype=torch.float32，
      取值全是 0.0 或 1.0。

    步骤：
      1. 先建一个全 0 的 (3, 15, 15) 张量；
      2. 扫描棋盘的 225 个格子：
           黑子 → 平面 0 对应位置写 1；
           白子 → 平面 1 对应位置写 1；
           空位 → 两个平面都保持 0；
      3. 如果轮到黑走，把平面 2 全部填 1；
         如果轮到白走，平面 2 保持全 0。
    """
    # planes[0] = 黑子图，planes[1] = 白子图，planes[2] = 轮次图。
    # 这里用 torch 张量，因为后面直接喂给 OzeanNet。
    planes = torch.zeros((3, SIZE, SIZE), dtype=torch.float32)

    # 逐格扫描；行、列顺序与棋盘/合法点/225 个 logits 保持一致。
    for row in range(SIZE):
        for col in range(SIZE):
            player = position.board[row][col]

            if player == BLACK:
                # 黑子只写平面 0；平面 1 保持 0。
                planes[0, row, col] = 1.0
            elif player == WHITE:
                # 白子只写平面 1；平面 0 保持 0。
                planes[1, row, col] = 1.0
            # 空位（EMPTY=0）不需要写，初始就是 0。

    # 轮次平面：整张图只有一个值。
    # turn == BLACK 时全 1；turn == WHITE 时保持全 0。
    if position.turn == BLACK:
        planes[2].fill_(1.0)

    return planes


def encode_batch(positions) -> torch.Tensor:
    """把多个 Position 编码成 (N, 3, 15, 15)。

    参数：
      positions : Position 的可迭代对象（list/tuple）。

    返回：
      在“样本”维度上堆叠后的张量：
        N 个局面 → (N, 3, 15, 15)

    用途：
      训练时一次前向多个样本，比逐个前向更省时间。
    """
    if not positions:
        raise ValueError("positions 不能为空")

    # torch.stack 会把每个 (3,15,15) 按第 0 维拼起来。
    return torch.stack([encode(position) for position in positions])
