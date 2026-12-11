"""Replay Buffer：存放自博弈产生的 Sample，训练时随机抽样。

为什么需要 Buffer：
  · 自博弈一局会连续产生很多样本，彼此高度相关；
  · 训练时如果只按顺序学，网络会“记住最近一局”；
  · 随机从 Buffer 抽样，能让一批数据更接近独立同分布。

容量：
  · capacity 是“最多保留多少条”；
  · 超过后丢最旧的样本（FIFO），避免内存无限增长。
"""

from __future__ import annotations

import random
from collections.abc import Iterable

from ozean_v4.selfplay import Sample


class ReplayBuffer:
    """固定容量的样本队列。"""

    def __init__(self, capacity: int = 10_000) -> None:
        """创建 Buffer。

        参数：
          capacity : 最多保留多少条 Sample，必须 >= 1。
        """
        if capacity < 1:
            raise ValueError("capacity 必须 >= 1")

        self.capacity = capacity
        # 用 list 保存样本；新样本 append 到末尾，超出容量时从头部删除。
        self.samples: list[Sample] = []

    def add(self, samples: Iterable[Sample]) -> None:
        """把一批样本加入 Buffer。

        参数：
          samples : 可迭代的 Sample（通常来自一局 GameRecord.samples）。
        """
        for sample in samples:
            self.samples.append(sample)

        # 超过容量时，丢掉最旧的（list 头部）样本。
        if len(self.samples) > self.capacity:
            del self.samples[: len(self.samples) - self.capacity]

    def sample(self, batch_size: int, rng: random.Random | None = None) -> list[Sample]:
        """随机抽 batch_size 条样本。

        参数：
          batch_size : 要抽多少条；
          rng        : 随机源；测试时传固定种子可复现。

        返回：
          一个 list[Sample]，长度最多为 len(self)。

        注意：
          如果 batch_size 大于当前样本数，就返回全部样本（打乱后）；
          不会因为样本不够而报错，训练初期这样更方便。
        """
        if batch_size < 1:
            raise ValueError("batch_size 必须 >= 1")
        if not self.samples:
            raise ValueError("Buffer 为空，不能抽样")

        rng = rng or random.Random()
        k = min(batch_size, len(self.samples))
        return rng.sample(self.samples, k=k)

    def __len__(self) -> int:
        """当前样本数。"""
        return len(self.samples)

    def clear(self) -> None:
        """清空 Buffer。"""
        self.samples.clear()
