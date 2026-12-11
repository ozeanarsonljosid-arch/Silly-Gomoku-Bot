"""训练循环：Sample → 输入张量 → 两个损失 → 反向传播 → 更新。

P4 只做“给定样本，怎么训练网络”，还不负责自己产生样本：
  样本由 P3 的 play_game 生成；
  P4 从 Buffer 抽样，做前向/损失/反向/优化器更新。

两个标签：
  π : MCTS 的访问分布，长度 225，用来训练 policy 头；
  z : 终局结果（当前行棋方视角），用来训练 value 头。

注意：
  policy 头的 225 个 logits 里，已占格也有输出；
  训练时必须 mask 掉非法格，否则 softmax 会把概率分给不能下的格子。
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path

import torch
from torch.nn import functional as F

from ozean_v4.env.board import SIZE, legal_moves
from ozean_v4.net.encoding import encode
from ozean_v4.net.model import OzeanNet
from ozean_v4.selfplay import Sample


@dataclass(frozen=True)
class TrainingBatch:
    """一次训练用的张量集合。

    字段：
      states   : (N, 3, 15, 15)，N 个局面；
      target_pi: (N, 225)，MCTS 访问分布；
      target_z : (N,)，终局结果；
      legal    : (N, 225)，bool，True=合法点。
    """

    states: torch.Tensor
    target_pi: torch.Tensor
    target_z: torch.Tensor
    legal: torch.Tensor


def make_batch(samples: list[Sample], device: str = "cpu") -> TrainingBatch:
    """把 Sample 列表转成训练张量。

    参数：
      samples : 一批 Sample；
      device  : "cpu" 或 "cuda"。

    返回：
      TrainingBatch。

    张量形状：
      states    (N, 3, 15, 15)
      target_pi (N, 225)
      target_z  (N,)
      legal     (N, 225) bool
    """
    if not samples:
        raise ValueError("samples 不能为空")

    device = torch.device(device)

    # ① 局面编码：每个 Sample 的 position → (3,15,15)，再堆成 (N,3,15,15)。
    states = torch.stack([encode(sample.position) for sample in samples]).to(device)

    # ② 策略标签：π 已经是长度 225 的 tuple/list，直接堆成矩阵。
    target_pi = torch.tensor(
        [sample.pi for sample in samples],
        dtype=torch.float32,
        device=device,
    )

    # ③ 价值标签：z 是 +1 / -1 / 0。
    target_z = torch.tensor(
        [sample.z for sample in samples],
        dtype=torch.float32,
        device=device,
    )

    # ④ 合法掩码：根据每个 position 的所有空位，把 (row*SIZE+col) 标成 True。
    legal = torch.zeros((len(samples), SIZE * SIZE), dtype=torch.bool, device=device)
    for index, sample in enumerate(samples):
        for row, col in legal_moves(sample.position):
            legal[index, row * SIZE + col] = True

    return TrainingBatch(states=states, target_pi=target_pi, target_z=target_z, legal=legal)


def policy_loss(logits: torch.Tensor, target_pi: torch.Tensor, legal: torch.Tensor) -> torch.Tensor:
    """策略交叉熵：让网络 policy 接近 MCTS 的 π。

    参数：
      logits    : (N, 225)，网络原始输出；
      target_pi : (N, 225)，MCTS 访问分布（总和 1，非法格 0）；
      legal     : (N, 225) bool，True=合法点。

    返回：
      标量 loss。

    为什么先 mask：
      网络对“已占格”也会输出 logits；
      如果直接 softmax，已占格会分到概率；
      但 target_pi 在已占格是 0，
      这会迫使网络去压低一个本来就不能下的位置。
      先把非法格设成 -1e9，softmax 后它们的概率≈0。
    """
    # mask 非法格：legal=False 的位置变成 -1e9（不是 -inf，避免数值问题）。
    masked_logits = logits.masked_fill(~legal, -1e9)

    # log_softmax 比“先 softmax 再 log”数值更稳。
    log_probs = F.log_softmax(masked_logits, dim=1)

    # 交叉熵：−Σ π_i · log p_i，再对 batch 取平均。
    return -(target_pi * log_probs).sum(dim=1).mean()


def value_loss(value: torch.Tensor, target_z: torch.Tensor) -> torch.Tensor:
    """价值 MSE：让网络 value 接近终局结果 z。

    参数：
      value    : (N,)，网络输出；
      target_z : (N,)，+1 / -1 / 0。

    返回：
      标量 loss。
    """
    return F.mse_loss(value, target_z)


def train_step(
    model: OzeanNet,
    optimizer: torch.optim.Optimizer,
    samples: list[Sample],
    device: str = "cpu",
) -> dict:
    """做一次参数更新，返回这一步的损失。

    参数：
      model     : OzeanNet；
      optimizer : 例如 Adam；
      samples   : 一个 batch 的 Sample；
      device    : CPU / cuda。

    返回：
      {"policy_loss": float, "value_loss": float, "total_loss": float}

    步骤：
      ① 切到训练模式；
      ② 清空上一步梯度；
      ③ 前向：logits, value；
      ④ 算两个损失并相加；
      ⑤ 反向传播；
      ⑥ 优化器更新参数。
    """
    model.train()
    batch = make_batch(samples, device=device)

    optimizer.zero_grad()

    logits, value = model(batch.states)
    p_loss = policy_loss(logits, batch.target_pi, batch.legal)
    v_loss = value_loss(value, batch.target_z)
    total = p_loss + v_loss

    total.backward()
    optimizer.step()

    return {
        "policy_loss": float(p_loss.item()),
        "value_loss": float(v_loss.item()),
        "total_loss": float(total.item()),
    }


def train_epoch(
    model: OzeanNet,
    optimizer: torch.optim.Optimizer,
    samples: list[Sample],
    *,
    batch_size: int = 32,
    device: str = "cpu",
    rng: random.Random | None = None,
) -> dict:
    """把样本打乱，按 batch 走一遍，返回平均损失。

    参数：
      samples    : 本轮所有 Sample；
      batch_size : 每个 batch 多少条；
      rng        : 打乱顺序用的随机源。
    """
    if not samples:
        raise ValueError("samples 不能为空")
    if batch_size < 1:
        raise ValueError("batch_size 必须 >= 1")

    rng = rng or random.Random()
    order = list(range(len(samples)))
    rng.shuffle(order)

    totals = {"policy_loss": 0.0, "value_loss": 0.0, "total_loss": 0.0}
    count = 0

    for start in range(0, len(order), batch_size):
        batch_indices = order[start : start + batch_size]
        batch_samples = [samples[index] for index in batch_indices]
        stats = train_step(model, optimizer, batch_samples, device=device)

        for key in totals:
            totals[key] += stats[key] * len(batch_samples)
        count += len(batch_samples)

    return {key: value / count for key, value in totals.items()}


def train(
    model: OzeanNet,
    optimizer: torch.optim.Optimizer,
    samples: list[Sample],
    *,
    epochs: int = 1,
    batch_size: int = 32,
    device: str = "cpu",
    rng: random.Random | None = None,
    log=print,
) -> list[dict]:
    """训练多个 epoch，返回每个 epoch 的平均损失。

    参数：
      epochs     : 训练几轮；
      batch_size : 每批样本数；
      log        : 打印函数；传 None 可静默。

    返回：
      history：list[dict]，每个元素是一轮的 {"epoch":..., "policy_loss":...}。
    """
    if epochs < 1:
        raise ValueError("epochs 必须 >= 1")

    rng = rng or random.Random()
    history = []

    for epoch in range(1, epochs + 1):
        stats = train_epoch(
            model,
            optimizer,
            samples,
            batch_size=batch_size,
            device=device,
            rng=rng,
        )
        stats["epoch"] = epoch
        history.append(stats)
        if log:
            log(
                f"epoch={epoch:>3}  "
                f"policy={stats['policy_loss']:.4f}  "
                f"value={stats['value_loss']:.4f}  "
                f"total={stats['total_loss']:.4f}"
            )

    return history


def save_checkpoint(
    model: OzeanNet,
    optimizer: torch.optim.Optimizer,
    path,
    *,
    extra: dict | None = None,
) -> None:
    """保存模型 + 优化器状态。

    为什么优化器也要存：
      Adam 内部有动量/方差，恢复训练时如果只加载模型，
      优化器状态会丢，训练曲线可能跳变。
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "extra": extra or {},
        },
        path,
    )


def load_checkpoint(
    model: OzeanNet,
    optimizer: torch.optim.Optimizer | None,
    path,
    *,
    map_location: str = "cpu",
) -> dict:
    """恢复模型 + 优化器；返回保存时的 extra 信息。"""
    checkpoint = torch.load(path, map_location=map_location)
    model.load_state_dict(checkpoint["model"])
    if optimizer is not None:
        optimizer.load_state_dict(checkpoint["optimizer"])
    return dict(checkpoint.get("extra", {}))
