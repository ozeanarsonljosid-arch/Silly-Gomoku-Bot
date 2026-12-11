"""Ozean-v4 的网络：小 CNN + policy/value 两个头。

整体数据流：
  输入  (N, 3, 15, 15)       N 个局面，每个 3 张 15×15 的图
    │
    ├─ Conv 3×3, 3→32 → ReLU
    ├─ Conv 3×3, 32→64 → ReLU
    ├─ Conv 3×3, 64→64 → ReLU
    │
    ├─ policy 头：Conv 1×1, 64→1 → 拉平
    │    输出 (N, 225) 个 logits，每个格子一个偏好分
    │
    └─ value 头：全局平均 → FC 64→64 → FC 64→1 → tanh
         输出 (N,) 个 value，每个局面一个胜率估计

这里只负责“看一眼”：
  · 它不 mask 已占格；
  · 它不 softmax；
  · 它不搜索。
这些是后面 MCTS 的工作。
"""

from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F


class OzeanNet(nn.Module):
    """3 层 3×3 卷积 + policy/value 双头，共 60,610 个可训练参数。"""

    def __init__(self) -> None:
        super().__init__()

        # ── 卷积主干 ────────────────────────────────────────────────
        # conv1：3 个输入通道（黑/白/轮次）→ 32 个输出通道。
        # 每个卷积核 3×3，padding=1 保证 15×15 进、15×15 出。
        # 参数：32 个核 × (3×3×3 权重 + 1 bias) = 896。
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=1)

        # conv2：32 个输入通道 → 64 个输出通道。
        # 每个核要同时看 32 个通道，所以权重形状 (64, 32, 3, 3)。
        # 参数：64 × (32×3×3 + 1) = 18,496。
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)

        # conv3：64 → 64，继续在局部特征上组合。
        # 参数：64 × (64×3×3 + 1) = 36,928。
        self.conv3 = nn.Conv2d(64, 64, kernel_size=3, padding=1)

        # ── policy 头 ───────────────────────────────────────────────
        # 1×1 卷积：对每个格子，把 64 个通道加权求和成 1 个数。
        # 输出 1 个通道，再拉平成 225 个 logits。
        # 参数：64 个权重 + 1 个 bias = 65。
        self.policy = nn.Conv2d(64, 1, kernel_size=1)

        # ── value 头 ────────────────────────────────────────────────
        # 先对每个通道做全局平均（15×15 → 1 个数），得到 64 个数；
        # 再经过两层全连接，输出 1 个胜率。
        # value_fc1：64 → 64，参数 64×64 + 64 = 4,160。
        self.value_fc1 = nn.Linear(64, 64)
        # value_fc2：64 → 1，参数 64 + 1 = 65。
        # 最后用 tanh 把输出压到 -1 ~ +1。
        self.value_fc2 = nn.Linear(64, 1)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """一次前向：棋盘张量 → (policy logits, value)。

        参数：
          x : (N, 3, 15, 15) 的 float32 张量。

        返回：
          logits : (N, 225)，未 mask、未 softmax 的偏好分；
          value  : (N,)，当前行棋方视角的胜率，范围 -1 ~ +1。
        """
        # 第 1 层卷积 + ReLU：
        #   (N,3,15,15) → (N,32,15,15)
        x = F.relu(self.conv1(x))

        # 第 2 层卷积 + ReLU：
        #   (N,32,15,15) → (N,64,15,15)
        x = F.relu(self.conv2(x))

        # 第 3 层卷积 + ReLU：
        #   (N,64,15,15) → (N,64,15,15)
        x = F.relu(self.conv3(x))

        # policy 头：
        #   (N,64,15,15) → Conv1×1 → (N,1,15,15)
        #   flatten(1) → (N,225)
        logits = self.policy(x).flatten(1)

        # value 头：
        #   对每个通道在 15×15 上取平均 → (N,64)
        #   FC 64→64 → ReLU → FC 64→1 → tanh → (N,1)
        #   squeeze(-1) → (N,)
        pooled = x.mean(dim=(2, 3))
        value = torch.tanh(self.value_fc2(F.relu(self.value_fc1(pooled))))
        return logits, value.squeeze(-1)

    def save(self, path) -> None:
        """把网络参数保存到文件。

        只保存 state_dict（权重 + bias），不保存模型结构；
        加载时用同一个类 OzeanNet 重建结构，再 load_state_dict。

        参数：
          path : 保存路径，例如 runs/checkpoints/p1.pt。
        """
        path = Path(path)
        # 父目录不存在就创建，避免 save 时报错。
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(self.state_dict(), path)

    @classmethod
    def load(cls, path, map_location="cpu"):
        """从 state_dict 恢复网络。

        参数：
          path         : save() 保存的文件；
          map_location : 把权重加载到哪个设备（CPU / cuda）。

        返回：
          已加载权重的 OzeanNet 实例。
        """
        model = cls()
        state = torch.load(path, map_location=map_location)
        model.load_state_dict(state)
        return model


class ResidualBlock(nn.Module):
    """128 通道残差块：两层 3×3 卷积 + BatchNorm + 跳连。"""

    def __init__(self, channels: int = 128) -> None:
        super().__init__()
        self.conv1 = nn.Conv2d(channels, channels, 3, padding=1)
        self.bn1 = nn.BatchNorm2d(channels)
        self.conv2 = nn.Conv2d(channels, channels, 3, padding=1)
        self.bn2 = nn.BatchNorm2d(channels)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = x
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.bn2(self.conv2(x))
        return F.relu(x + residual)


class OzeanNetLarge(OzeanNet):
    """约 63 万参数版本：128 通道 + 2 个残差块。

    输入/输出接口和 OzeanNet 完全一致；
    旧权重仍是 OzeanNet（60,610），新权重用这个类加载。
    """

    def __init__(self, channels: int = 128, blocks: int = 2) -> None:
        super(OzeanNet, self).__init__()
        self.channels = channels

        self.stem = nn.Conv2d(3, channels, 3, padding=1)
        self.stem_bn = nn.BatchNorm2d(channels)
        self.blocks = nn.ModuleList(
            [ResidualBlock(channels) for _ in range(blocks)]
        )

        self.policy = nn.Conv2d(channels, 1, 1)
        self.value_fc1 = nn.Linear(channels, 64)
        self.value_fc2 = nn.Linear(64, 1)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = F.relu(self.stem_bn(self.stem(x)))
        for block in self.blocks:
            x = block(x)

        logits = self.policy(x).flatten(1)
        pooled = x.mean(dim=(2, 3))
        value = torch.tanh(self.value_fc2(F.relu(self.value_fc1(pooled))))
        return logits, value.squeeze(-1)


def load_model(path, map_location="cpu") -> OzeanNet:
    """按 state_dict 的形状自动选择 60k 还是 63 万参数架构。

    支持：
      · weights.pt：直接 state_dict；
      · checkpoint.pt：{"model": state_dict, ...}。
    """
    state = torch.load(path, map_location=map_location)
    if isinstance(state, dict) and "model" in state:
        state = state["model"]

    if any(key.startswith("stem.") for key in state):
        model: OzeanNet = OzeanNetLarge()
    else:
        model = OzeanNet()
    model.load_state_dict(state)
    return model



def count_parameters(model: nn.Module) -> int:
    """统计可训练参数总数。

    遍历模型里所有 parameter，只累加 requires_grad=True 的：
      OzeanNet 默认全部可训练 → 返回 60,610。
    """
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
