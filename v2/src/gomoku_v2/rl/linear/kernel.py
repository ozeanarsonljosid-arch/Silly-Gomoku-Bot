"""可选加速内核：用 ctypes 调 native/gomoku_kernel.dll。

设计原则：
    · DLL 是**可选的**——没有它就退回纯 Python，测试照样过
    · 只加速"给一批候选打分"这一件事，规则/训练/服务仍在 Python
    · 编译：`powershell -File native/build.ps1`（需要 g++）

环境变量 GOMOKU_KERNEL_DLL 可以指定别的 dll 路径（测试用）。
"""

import ctypes
import os
from pathlib import Path

from gomoku_v2.features import PATTERNS, SIZE, move_features_fast, window_counts

_DLL_NAME = "gomoku_kernel.dll"
_DEFAULT_PATH = Path(__file__).resolve().parents[4] / "native" / _DLL_NAME
_NORMALIZER = 572.0

_lib = None
_tried = False


def dll_path() -> Path:
    override = os.environ.get("GOMOKU_KERNEL_DLL")
    return Path(override) if override else _DEFAULT_PATH


def _load():
    global _lib, _tried
    if _tried:
        return _lib
    _tried = True

    path = dll_path()
    if not path.is_file():
        return None
    try:
        lib = ctypes.CDLL(str(path))
        lib.gomoku_score_candidates.argtypes = [
            ctypes.POINTER(ctypes.c_uint8),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_float),
            ctypes.POINTER(ctypes.c_float),
        ]
        lib.gomoku_score_candidates.restype = ctypes.c_int
        _lib = lib
    except OSError:
        _lib = None
    return _lib


def available() -> bool:
    return _load() is not None


def reset_cache() -> None:
    """测试用：清掉已加载的 dll。"""
    global _lib, _tried
    _lib = None
    _tried = False


def _flatten(board) -> bytes:
    data = bytearray(SIZE * SIZE)
    for row in range(SIZE):
        line = board[row]
        base = row * SIZE
        for col in range(SIZE):
            data[base + col] = line[col]
    return bytes(data)


def score_python(board, player: int, moves, weights) -> list[float]:
    """纯 Python 兜底实现（与内核逐位一致，测试拿它当参照）。"""
    base = window_counts(board, player)
    result = []
    for move in moves:
        features = move_features_fast(board, move, player, base)
        result.append(sum(w * f for w, f in zip(weights, features)) / _NORMALIZER)
    return result


def score_candidates(board, player: int, moves, weights) -> list[float]:
    """一次算完所有候选的 Q 值（有 DLL 用 C++，否则纯 Python）。"""
    if not moves:
        return []

    lib = _load()
    if lib is None:
        return score_python(board, player, moves, weights)

    cells = (ctypes.c_uint8 * (SIZE * SIZE)).from_buffer_copy(_flatten(board))
    flat_moves = (ctypes.c_int * (2 * len(moves)))()
    for i, (row, col) in enumerate(moves):
        flat_moves[2 * i] = row
        flat_moves[2 * i + 1] = col

    flat_weights = (ctypes.c_float * PATTERNS)()
    for i, value in enumerate(weights):
        flat_weights[i] = float(value)

    out = (ctypes.c_float * len(moves))()
    status = lib.gomoku_score_candidates(cells, player, flat_moves, len(moves),
                                         flat_weights, out)
    if status != 0:
        raise RuntimeError(f"kernel failed with status {status}")
    return [float(out[i]) for i in range(len(moves))]
