// 五子棋线性评估的内核（纯 C，无依赖，用 ctypes 调用）。
//
// 为什么只做这一段：
//   一次走子要评估约 100 个候选 × 32 个特征，
//   Python 版约 1 ms，这里是它的几十倍之一。
//   规则、训练、服务仍留在 Python，便于阅读和修改。
//
// 接口（extern "C"，ctypes 直接绑）：
//   int gomoku_score_candidates(const uint8_t* board, int player,
//                               const int* moves, int count,
//                               const float* weights, float* out)
//   board    225 字节，行优先，0 空 / 1 黑 / 2 白
//   moves    count 对 (row, col)
//   weights  32 个 float
//   out      count 个 float（Q 值），返回 0 表示成功，-1 表示参数错

#include <cstdint>
#include <vector>

namespace {

constexpr int SIZE = 15;
constexpr int WINDOW = 5;
constexpr int PATTERNS = 32;
constexpr int CELLS = SIZE * SIZE;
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

/// 返回窗口的位掩码；窗口里有对方子时返回 -1（作废）。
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

}  // namespace

extern "C" int gomoku_score_candidates(const uint8_t* board, int player,
                                       const int* moves, int count,
                                       const float* weights, float* out) {
    if (board == nullptr || moves == nullptr || weights == nullptr || out == nullptr) {
        return -1;
    }
    if (player != 1 && player != 2) {
        return -1;
    }
    if (count <= 0) {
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
        const int row = moves[2 * i];
        const int col = moves[2 * i + 1];
        if (row < 0 || row >= SIZE || col < 0 || col >= SIZE) {
            return -1;
        }
        const int cell = row * SIZE + col;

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
