// ============================================================================
//  score.cpp —— 线性评估模型的"C++ 加速内核"
// ============================================================================
//
//  ┌──────────────────────────────────────────────────────────────────────┐
//  │  这个文件现在有两个入口，对应两代特征：                                 │
//  │                                                                      │
//  │  gomoku_score_candidates        （v1：单视角 32 维，保留兼容）         │
//  │  gomoku_score_candidates_dual   （v2：双视角 64 维，当前主路径）       │
//  │                                                                      │
//  │  Python 侧 kernel.py 按 weights 长度自动选择：                        │
//  │    len == 64 → dual                                                  │
//  │    len == 32 → 旧入口                                                 │
//  └──────────────────────────────────────────────────────────────────────┘
//
//  伪代码（dual 版本）：
//
//  score_candidates_dual(board, player, moves, weights):
//      opponent ← 另一个颜色
//
//      // 第一步：数"落子前"的两半窗口
//      base_own[0..31], base_opp[0..31] ← 0
//      for 每个窗口 w in 572 个窗口:
//          my  ← 把 w 编码成 5 位（我方子为 1；有对方子则作废）
//          th  ← 把 w 编码成 5 位（对方子为 1；有我方子则作废）
//          if my >= 0: base_own[my] += 1
//          if th >= 0: base_opp[th] += 1
//
//      // 第二步：逐个候选，增量更新再算分
//      for 每个候选落点 a in moves:
//          own ← base_own 的副本
//          opp ← base_opp 的副本
//          for 每个经过 a 的窗口 w（至多 20 个）:
//              old_own ← w 的旧我方掩码
//              if old_own >= 0:
//                  own[old_own] -= 1
//                  own[old_own | (1<<slot)] += 1
//              old_opp ← w 的旧对方掩码
//              if old_opp >= 0:
//                  opp[old_opp] -= 1          // 我方落子把这窗对对方堵死
//          Q[a] ← (Σ_k w_own[k]·own[k] + Σ_k w_opp[k]·opp[k]) / 572
//
//      return Q
//
//  【v2 与 v1 的区别】
//      v1 只数"我方"的 32 类窗口；v2 同时数"对方"的 32 类。
//      对方那半的权重是负数，所以"对方三连/四连"会直接扣分——
//      这是 v2 能学会防守的关键（见 docs/decisions.md D30）。
//
//  为什么这段值得用 C++ 写：
//      Python 每次走子要评估约 100 个候选，每个候选要重算 32/64 类计数；
//      旧版实测 1.8 毫秒/手。C++ 里这些循环就是纯数组运算，快 30 倍以上。
//
//  怎么被 Python 调用：
//      编译成 gomoku_kernel.dll，ctypes 加载。
//      · 函数必须 extern "C"（否则 C++ 名字修饰，ctypes 找不到）
//      · 参数只能是 C 基本类型和裸指针
//      · 内存由 Python 持有，C 函数只在调用期间借用，绝不保存指针
//
//  数据约定（与 kernel.py 严格对应）：
//      board     225 字节，行优先：row * 15 + col；0 空、1 黑、2 白
//      player    1 或 2
//      moves     长度 2*count 的 int 数组：(row, col) 依次排列
//      weights   dual 入口 64 个 float（own 32 + opp 32）；
//                旧入口 32 个 float
//      out       长度 count 的 float 数组
//
//  返回：0 成功；-1 参数不合法。
//
//  为什么用 float 而不是 double：
//      权重和分数都在 ±1 量级，float32 精度（约 1e-7）足够；
//      内存减半、转换更快。测试断言"与纯 Python 差 < 1e-6"。
//
//  为什么编译要加 -static：
//      MinGW 默认让 DLL 动态依赖 libstdc++ / libwinpthread，
//      Python 进程找不到会加载失败；-static 把运行库打进去。
// ============================================================================

#include <cstdint>
#include <vector>

namespace {

constexpr int SIZE = 15;            // 棋盘边长
constexpr int WINDOW = 5;           // 窗口长度
constexpr int PATTERNS = 32;        // 单视角模式数（5 位掩码）
constexpr int CELLS = SIZE * SIZE;  // 225

constexpr float NORMALIZER = 572.0f;

struct Window {
    int cells[WINDOW];
};

struct CellWindow {
    int window;
    int slot;
};

std::vector<Window> g_windows;
std::vector<CellWindow> g_cell_windows[CELLS];

// 建表：572 个窗口 + 每格覆盖的 (窗口, 槽位)。与 Python features.py 一致。
void build_tables() {
    if (!g_windows.empty()) {
        return;
    }

    const int dirs[4][2] = {{0, 1}, {1, 0}, {1, 1}, {1, -1}};

    for (const auto& dir : dirs) {
        for (int row = 0; row < SIZE; ++row) {
            for (int col = 0; col < SIZE; ++col) {
                const int end_row = row + dir[0] * (WINDOW - 1);
                const int end_col = col + dir[1] * (WINDOW - 1);
                if (end_row < 0 || end_row >= SIZE || end_col < 0 || end_col >= SIZE) {
                    continue;
                }

                Window window{};
                for (int i = 0; i < WINDOW; ++i) {
                    window.cells[i] = (row + dir[0] * i) * SIZE + (col + dir[1] * i);
                }

                const int index = static_cast<int>(g_windows.size());
                g_windows.push_back(window);

                for (int i = 0; i < WINDOW; ++i) {
                    g_cell_windows[window.cells[i]].push_back({index, i});
                }
            }
        }
    }
}

// 返回窗口对 player 的掩码；含 opponent 子则返回 -1（整窗作废）。
inline int alive_mask(const uint8_t* board, const Window& window, int player, int opponent) {
    int mask = 0;
    for (int i = 0; i < WINDOW; ++i) {
        const int value = board[window.cells[i]];
        if (value == opponent) {
            return -1;
        }
        if (value == player) {
            mask |= 1 << i;
        }
    }
    return mask;
}

inline bool valid_args(const uint8_t* board, int player, const int* moves, int count,
                       const float* weights, const float* out) {
    if (board == nullptr || moves == nullptr || weights == nullptr || out == nullptr) {
        return false;
    }
    if (player != 1 && player != 2) {
        return false;
    }
    if (count <= 0) {
        return false;
    }
    return true;
}

// 候选坐标校验；全部合法返回 true。
bool valid_moves(const int* moves, int count) {
    for (int i = 0; i < count; ++i) {
        const int row = moves[2 * i];
        const int col = moves[2 * i + 1];
        if (row < 0 || row >= SIZE || col < 0 || col >= SIZE) {
            return false;
        }
    }
    return true;
}

}  // namespace

// ============================================================================
//  入口 1：v1 单视角 32 维（旧版本保留，兼容老实验）
// ============================================================================
extern "C" int gomoku_score_candidates(const uint8_t* board, int player,
                                       const int* moves, int count,
                                       const float* weights, float* out) {
    if (!valid_args(board, player, moves, count, weights, out)) {
        return -1;
    }
    if (!valid_moves(moves, count)) {
        return -1;
    }

    build_tables();

    const int opponent = (player == 1) ? 2 : 1;

    int base[PATTERNS] = {0};
    for (const auto& window : g_windows) {
        const int mask = alive_mask(board, window, player, opponent);
        if (mask >= 0) {
            ++base[mask];
        }
    }

    for (int i = 0; i < count; ++i) {
        const int cell = moves[2 * i] * SIZE + moves[2 * i + 1];

        int counts[PATTERNS];
        for (int k = 0; k < PATTERNS; ++k) {
            counts[k] = base[k];
        }

        for (const auto& entry : g_cell_windows[cell]) {
            const int old_mask = alive_mask(board, g_windows[entry.window], player, opponent);
            if (old_mask < 0) {
                continue;
            }
            const int new_mask = old_mask | (1 << entry.slot);
            --counts[old_mask];
            ++counts[new_mask];
        }

        float score = 0.0f;
        for (int k = 0; k < PATTERNS; ++k) {
            score += weights[k] * static_cast<float>(counts[k]);
        }
        out[i] = score / NORMALIZER;
    }

    return 0;
}

// ============================================================================
//  入口 2：v2 双视角 64 维（当前主路径）
// ============================================================================
//
//  weights 布局：weights[0..31] = 我方 32 类；weights[32..63] = 对方 32 类。
//  对方那半通常是负数。
// ============================================================================
extern "C" int gomoku_score_candidates_dual(const uint8_t* board, int player,
                                            const int* moves, int count,
                                            const float* weights, float* out) {
    if (!valid_args(board, player, moves, count, weights, out)) {
        return -1;
    }
    if (!valid_moves(moves, count)) {
        return -1;
    }

    build_tables();

    const int opponent = (player == 1) ? 2 : 1;

    // ① 两半基础计数
    int base_own[PATTERNS] = {0};
    int base_opp[PATTERNS] = {0};
    for (const auto& window : g_windows) {
        const int my_mask = alive_mask(board, window, player, opponent);
        if (my_mask >= 0) {
            ++base_own[my_mask];
        }
        const int their_mask = alive_mask(board, window, opponent, player);
        if (their_mask >= 0) {
            ++base_opp[their_mask];
        }
    }

    // ② 逐个候选：增量更新 + 64 维点积
    for (int i = 0; i < count; ++i) {
        const int cell = moves[2 * i] * SIZE + moves[2 * i + 1];

        int own[PATTERNS];
        int opp[PATTERNS];
        for (int k = 0; k < PATTERNS; ++k) {
            own[k] = base_own[k];
            opp[k] = base_opp[k];
        }

        for (const auto& entry : g_cell_windows[cell]) {
            const auto& window = g_windows[entry.window];

            const int old_own = alive_mask(board, window, player, opponent);
            if (old_own >= 0) {
                const int new_own = old_own | (1 << entry.slot);
                --own[old_own];
                ++own[new_own];
            }

            const int old_opp = alive_mask(board, window, opponent, player);
            if (old_opp >= 0) {
                --opp[old_opp];   // 我方落子 → 该窗对对方作废
            }
        }

        float score = 0.0f;
        for (int k = 0; k < PATTERNS; ++k) {
            score += weights[k] * static_cast<float>(own[k]);
            score += weights[PATTERNS + k] * static_cast<float>(opp[k]);
        }
        out[i] = score / NORMALIZER;
    }

    return 0;
}

// ============================================================================
//  线程安全说明
// ============================================================================
//  build_tables() 的懒初始化不是线程安全的；当前用法是单线程调用。
//  若将来并行，用 std::once_flag 包一层即可（表建成后只读）。
// ============================================================================
