"""读取 KataGo-Gomoku 蒸馏数据，转换成 v4 的 Sample。

数据格式（fs15x）：
  binaryInputNCHWPacked : (N, 22, 29) uint8，按 bit 打包
  policyTargetsNCMove   : (N, 2, 226) int16，前 225 个是棋盘，最后一个是 pass
  globalTargetsNC       : (N, 64) float32，前 3 个是胜/负/和概率

我们只取：
  · 棋盘：channel 1 = 己方（行棋方），channel 2 = 对方；
  · policy：前 225 个，去掉 pass，按合法点归一化；
  · value：p(win) - p(loss)，作为 tanh 标量目标。

注意：
  · 数据集没有“上一手”坐标，v4 的 encode 不使用 last_move；
  · 非法/计数不一致的样本直接跳过；
  · 这个模块不依赖 v3。
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ozean_v4.env.board import BLACK, SIZE, WHITE, Position
from ozean_v4.selfplay import Sample

PACKED_CHANNELS = 22
POLICY_SIZE = SIZE * SIZE
PADDED = ((SIZE * SIZE + 7) // 8) * 8


def _unpack_board(packed: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(22, L) 的 bit 串 → 己方/对方两个 15×15 的 0/1 棋盘。

    同时兼容单条 (22,L) 和一批 (N,22,L)；这里只取第一条。
    """
    if packed.ndim == 2:
        packed = packed[None, :, :]
    bits = np.unpackbits(packed, axis=2)
    board = bits[:, :, :SIZE * SIZE].reshape(
        1, PACKED_CHANNELS, SIZE, SIZE
    )
    return board[0, 1].astype(np.int8), board[0, 2].astype(np.int8)


def _turn_from_counts(own: np.ndarray, opposite: np.ndarray) -> int | None:
    """从棋子数推断行棋方。

    标准五子棋黑先、无 pass：
      · 黑=白       → 轮到黑；
      · 黑=白+1     → 轮到白。
    数据集里 own=行棋方，opposite=对手：
      · own==opposite       → 行棋方是黑；
      · opposite==own+1     → 行棋方是白。
    """
    own_count = int(own.sum())
    opp_count = int(opposite.sum())
    if own_count == opp_count:
        return BLACK
    if opp_count == own_count + 1:
        return WHITE
    return None


def decode_arrays(
    packed: np.ndarray,
    policy: np.ndarray,
    targets: np.ndarray,
) -> Sample | None:
    """把一条 npz 记录转成 v4 的 Sample；非法返回 None。"""
    own, opposite = _unpack_board(packed)
    if np.any(own + opposite > 1):
        return None

    turn = _turn_from_counts(own, opposite)
    if turn is None:
        return None

    if turn == BLACK:
        black, white = own, opposite
    else:
        black, white = opposite, own

    board = tuple(
        tuple(
            BLACK if black[row][col] else WHITE if white[row][col] else 0
            for col in range(SIZE)
        )
        for row in range(SIZE)
    )

    legal = [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if board[row][col] == 0
    ]
    if not legal:
        return None

    values = policy[:POLICY_SIZE].astype(np.float64)
    legal_values = np.array([values[row * SIZE + col] for row, col in legal])
    total = legal_values.sum()
    if total <= 0:
        return None

    pi = [0.0] * POLICY_SIZE
    for (row, col), value in zip(legal, legal_values / total):
        pi[row * SIZE + col] = float(value)

    # globalTargetsNC 前 3 个是胜/负/和概率；先归一化，再取期望。
    outcome = targets[:3].astype(np.float64)
    outcome_sum = outcome.sum()
    if outcome_sum <= 0:
        return None
    outcome = outcome / outcome_sum
    z = float(outcome[0] - outcome[1])

    position = Position(
        board=board,
        turn=turn,
        last_move=None,
    )
    return Sample(position=position, pi=tuple(pi), z=z)


def load_shard(
    path: str | Path,
    *,
    start: int = 0,
    limit: int | None = None,
) -> list[Sample]:
    """读取一个 npz shard；start/limit 用于不重叠切分。"""
    samples: list[Sample] = []
    with np.load(path, allow_pickle=False) as data:
        packed = data["binaryInputNCHWPacked"]
        policy = data["policyTargetsNCMove"][:, 0, :]
        targets = data["globalTargetsNC"]

        end = len(packed) if limit is None else min(start + limit, len(packed))
        for index in range(start, end):
            sample = decode_arrays(
                packed[index],
                policy[index],
                targets[index],
            )
            if sample is not None:
                samples.append(sample)
    return samples


def load_shards(
    paths,
    *,
    offset_per_shard: int = 0,
    limit_per_shard: int | None = None,
) -> list[Sample]:
    """读取多个 shard；offset/limit 用于切成互不重叠的几段。"""
    samples: list[Sample] = []
    for path in paths:
        samples.extend(
            load_shard(
                path,
                start=offset_per_shard,
                limit=limit_per_shard,
            )
        )
    return samples
