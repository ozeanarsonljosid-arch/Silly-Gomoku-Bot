"""把 OzeanNet 包成 MCTS 能用的 evaluator。

MCTS 的约定是：
  evaluator(position) -> (225 个 logits, 一个 value)

但 OzeanNet 的 forward 接收的是 (N, 3, 15, 15) 张量，
所以这里要做三件事：
  ① 用 encode(position) 把棋盘变成 3×15×15；
  ② 加 batch 维，变成 (1, 3, 15, 15)；
  ③ 调用网络，取第一个样本，转成 Python list / float。

为什么要 no_grad：
  MCTS 只“使用”网络，不训练网络；
  不记录梯度可以省内存、也避免误把搜索图带进反向传播。
"""

import torch

from ozean_v4.env.board import Position
from ozean_v4.net.encoding import encode
from ozean_v4.net.model import OzeanNet


class NetEvaluator:
    """可调用对象：输入 Position，输出 (logits, value)。"""

    def __init__(self, model: OzeanNet, device: str = "cpu") -> None:
        """保存网络，并把它放到指定设备上。

        参数：
          model  : OzeanNet 实例；
          device : "cpu" 或 "cuda"。
        """
        self.device = torch.device(device)
        self.model = model.to(self.device)
        # 搜索/评估时网络只前向，不训练；
        # eval() 会关闭 dropout/BN 的训练行为（本网络没有，但保持好习惯）。
        self.model.eval()

    def __call__(self, position: Position) -> tuple[list[float], float]:
        """评估一个局面。

        参数：
          position : 规则层的 Position。

        返回：
          logits : 长度 225 的 Python list，未 mask、未 softmax；
          value  : Python float，当前行棋方视角，范围约 -1 ~ +1。
        """
        # encode 返回 (3,15,15)；unsqueeze(0) 加 batch 维 → (1,3,15,15)。
        tensor = encode(position).unsqueeze(0).to(self.device)

        # 只做前向，不建计算图。
        with torch.no_grad():
            logits, value = self.model(tensor)

        # logits: (1,225) → 取出第 0 个样本 → list[float]
        # value : (1,)   → 取出标量 → float
        return logits[0].tolist(), float(value.item())
