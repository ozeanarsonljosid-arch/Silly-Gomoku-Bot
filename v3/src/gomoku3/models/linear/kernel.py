"""models/linear/kernel.py —— 给 Python 用的"C++ 打分内核"包装层（可选）。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 一句话原理
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 score.cpp 被编译成一个动态库（gomoku_kernel.dll）。
 这个文件用 Python 标准库 ctypes 把它"当成一个普通函数"来调用：
 进门前把 Python 数据翻译成 C 数组，调用，出门再把结果翻译回 Python 列表。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 伪代码（整个文件的流程）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  score_candidates(board, player, moves, weights):
      如果 moves 为空: 返回 []
      库 ← 加载 dll（失败则返回 None）
      如果 库 为空: 返回 score_python(...)      // 没有 dll 就退回纯 Python

      board_array   ← 把 15×15 棋盘压成 225 字节
      moves_array   ← 把 [(r,c), ...] 压成 [r1,c1,r2,c2,...]
      weights_array ← 64 个 float（v2 双视角）或 32 个（v1 旧入口）
      out_array     ← 先占好位置，装 n 个 float

      长度 64 → 调 dual 入口；长度 32 → 调旧入口
      状态 ← 库.算分(...)
      如果 状态 != 0: 报错
      返回 out_array 里的 n 个数
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 为什么要有纯 Python 兜底：
     别人拿到仓库、没装编译器时，工程仍要能跑、测试仍要能过。
     兜底实现和 C++ 版本算的是同一个公式，测试断言两者差 < 1e-6。
"""

import ctypes          # Python 标准库：调 C 动态库
import os              # 读环境变量（测试重定向 dll 路径用）
from pathlib import Path

from gomoku3.env.board import SIZE
from gomoku3.models.linear.features import PATTERNS, move_features_fast, window_features

# 编译产物文件名（由 native/build.ps1 生成）
_DLL_NAME = "gomoku_kernel.dll"

# 默认位置：v2/native/gomoku_kernel.dll
#   __file__ = v3/src/gomoku3/models/linear/kernel.py
#   parents[0]=linear  [1]=models  [2]=gomoku3  [3]=src  [4]=v3
_DEFAULT_PATH = Path(__file__).resolve().parents[4] / "native" / _DLL_NAME

# 与 C++ 侧 NORMALIZER = 572 保持一致
_NORMALIZER = 572.0

# 缓存：dll 只加载一次；_tried 防止每次调用都去磁盘找文件
_lib = None
_tried = False


# ────────────────────────────────────────────────────────────────────────
#  一、找到并加载 dll
# ────────────────────────────────────────────────────────────────────────


def dll_path() -> Path:
    """dll 的实际路径；测试可用环境变量 GOMOKU_KERNEL_DLL 覆盖。"""
    override = os.environ.get("GOMOKU_KERNEL_DLL")
    return Path(override) if override else _DEFAULT_PATH


def _load():
    """加载 dll 并声明函数签名；失败返回 None（不抛异常）。"""
    global _lib, _tried
    if _tried:
        return _lib          # 已经试过，直接用上次结果
    _tried = True

    path = dll_path()
    if not path.is_file():
        return None          # 没编译过 → 走纯 Python 兜底

    try:
        lib = ctypes.CDLL(str(path))

        # argtypes 是"参数类型清单"，restype 是"返回值类型"。
        # 不声明的话，ctypes 会把指针当整数传，调用时直接崩。
        lib.gomoku_score_candidates.argtypes = [
            ctypes.POINTER(ctypes.c_uint8),   # board：225 字节
            ctypes.c_int,                     # player：1 或 2
            ctypes.POINTER(ctypes.c_int),     # moves：2n 个 int
            ctypes.c_int,                     # count：候选个数
            ctypes.POINTER(ctypes.c_float),   # weights：32 个 float（v1 旧入口）
            ctypes.POINTER(ctypes.c_float),   # out：n 个 float（由 C 写入）
        ]
        lib.gomoku_score_candidates.restype = ctypes.c_int

        # v2 双视角入口（64 个权重）；老的 dll 可能没有这个符号
        if hasattr(lib, "gomoku_score_candidates_dual"):
            lib.gomoku_score_candidates_dual.argtypes = [
                ctypes.POINTER(ctypes.c_uint8),
                ctypes.c_int,
                ctypes.POINTER(ctypes.c_int),
                ctypes.c_int,
                ctypes.POINTER(ctypes.c_float),   # weights：64 个 float
                ctypes.POINTER(ctypes.c_float),
            ]
            lib.gomoku_score_candidates_dual.restype = ctypes.c_int
        _lib = lib
    except OSError:
        _lib = None          # dll 存在但缺依赖等情况，同样退回兜底
    return _lib


def available() -> bool:
    """当前环境有没有可用的 dll。"""
    return _load() is not None


def reset_cache() -> None:
    """清掉加载缓存（测试里切换 dll 路径时用）。"""
    global _lib, _tried
    _lib = None
    _tried = False


# ────────────────────────────────────────────────────────────────────────
#  二、把 Python 数据翻译成 C 数组（这一步叫"编组" / marshalling）
# ────────────────────────────────────────────────────────────────────────


def _flatten_board(board) -> bytes:
    """15×15 的嵌套 tuple → 225 字节，行优先。

    例：board[0][1] 对应返回的第 1 个字节。
    """
    data = bytearray(SIZE * SIZE)
    for row in range(SIZE):
        line = board[row]
        base = row * SIZE
        for col in range(SIZE):
            data[base + col] = line[col]
    return bytes(data)


# ────────────────────────────────────────────────────────────────────────
#  三、纯 Python 兜底：和 C++ 算的是同一个公式
# ────────────────────────────────────────────────────────────────────────


def score_python(board, player: int, moves, weights) -> list[float]:
    """不依赖 dll 的实现，测试拿它当"标准答案"。

    公式：Q(s,a) = (Σ_k w_k · f_k) / 572
         f 由 features.move_features_fast 算（只重算受影响的窗口）
    """
    base = window_features(board, player)
    result = []
    for move in moves:
        features = move_features_fast(board, move, player, base)
        value = sum(w * f for w, f in zip(weights, features)) / _NORMALIZER
        result.append(value)
    return result


# ────────────────────────────────────────────────────────────────────────
#  四、对外主函数
# ────────────────────────────────────────────────────────────────────────


def score_candidates(board, player: int, moves, weights) -> list[float]:
    """一次算完所有候选的 Q 值。

    参数：
        board    15×15 的 tuple/list（0 空、1 黑、2 白）
        player   1 或 2：这一手谁在下
        moves    候选落点 [(row, col), ...]
        weights  64 个权重（v2 双视角，走 dual 入口）
                 或 32 个（v1 旧格式，走旧入口）

    返回：
        与 moves 等长的 float 列表（Q 值）
    """
    if not moves:
        return []

    lib = _load()
    if lib is None:
        return score_python(board, player, moves, weights)   # 兜底

    dual = len(weights) == 2 * PATTERNS
    function = getattr(lib, "gomoku_score_candidates_dual", None) if dual else lib.gomoku_score_candidates
    if function is None:
        return score_python(board, player, moves, weights)   # 老 dll 没有 dual 符号

    # ---- 编组：Python 容器 → C 数组 ----
    # from_buffer_copy：把 bytes 复制成一块 ctypes 管理的 225 字节内存
    cells = (ctypes.c_uint8 * (SIZE * SIZE)).from_buffer_copy(_flatten_board(board))

    # moves 展平成一维：[(r1,c1), (r2,c2)] → [r1,c1,r2,c2]
    flat_moves = (ctypes.c_int * (2 * len(moves)))()
    for i, (row, col) in enumerate(moves):
        flat_moves[2 * i] = row
        flat_moves[2 * i + 1] = col

    # 权重转成 c_float 数组（C++ 侧接口就是 float）
    weight_count = 2 * PATTERNS if dual else PATTERNS
    flat_weights = (ctypes.c_float * weight_count)()
    for i, value in enumerate(weights):
        flat_weights[i] = float(value)

    # 输出数组：先按 n 个 float 分配好，由 C++ 写满
    out = (ctypes.c_float * len(moves))()

    # ---- 调用：注意传的是"数组对象"，ctypes 会自动转成指针 ----
    status = function(cells, player, flat_moves, len(moves), flat_weights, out)
    if status != 0:
        raise RuntimeError(f"kernel failed with status {status}")

    # ---- 编组回来：C 数组 → Python list ----
    return [float(out[i]) for i in range(len(moves))]
