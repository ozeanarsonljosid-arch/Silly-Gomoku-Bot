"""Ozean-v4 的网络：小 CNN + policy/value 两个头。

输入 : (N, 3, 15, 15)
输出 :
  logits : (N, 225)  每个空位的偏好（未 mask、未 softmax）
  value  : (N,)      当前行棋方胜率（-1 ~ +1）
"""

from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F


class OzeanNet(nn.Module):
    """3 层 3×3 卷积 + policy/value 双头，约 6 万参数。"""

    def __init__(self) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.conv3 = nn.Conv2d(64, 64, kernel_size=3, padding=1)

        self.policy = nn.Conv2d(64, 1, kernel_size=1)
        self.value_fc1 = nn.Linear(64, 64)
        self.value_fc2 = nn.Linear(64, 1)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = F.relu(self.conv1(x))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))

        logits = self.policy(x).flatten(1)          # (N, 225)
        pooled = x.mean(dim=(2, 3))                 # (N, 64)
        value = torch.tanh(self.value_fc2(F.relu(self.value_fc1(pooled))))
        return logits, value.squeeze(-1)            # (N, 225), (N,)

    def save(self, path) -> None:
        """保存 state_dict；父目录不存在时自动创建。"""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(self.state_dict(), path)

    @classmethod
    def load(cls, path, map_location="cpu"):
        """从 state_dict 恢复网络。"""
        model = cls()
        state = torch.load(path, map_location=map_location)
        model.load_state_dict(state)
        return model


def count_parameters(model: nn.Module) -> int:
    """可训练参数总数。"""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
