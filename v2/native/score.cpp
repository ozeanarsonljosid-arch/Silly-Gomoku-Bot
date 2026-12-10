// ============================================================================
//  score.cpp —— 线性评估模型的"C++ 加速内核"
// ============================================================================
//
//  ┌──────────────────────────────────────────────────────────────────────┐
//  │  伪代码（先看这个，再看真实代码）                                      │
//  ├──────────────────────────────────────────────────────────────────────┤
//  │                                                                      │
//  │  score_candidates(board, player, moves, weights):                    │
//  │      opponent ← 另一个颜色                                            │
//  │                                                                      │
//  │      // 第一步：数"落子前"的 32 类窗口                                │
//  │      base[0..31] ← 0                                                 │
//  │      for 每个窗口 w in 572 个窗口:                                    │
//  │          mask ← 把 w 的五格编码成 5 位（我方子为 1，对方子则作废）      │
//  │          if w 里没有对方子:                                           │
//  │              base[mask] ← base[mask] + 1                             │
//  │                                                                      │
//  │      // 第二步：逐个候选，增量更新再算分                              │
//  │      for 每个候选落点 a in moves:                                     │
//  │          counts ← base 的副本                                        │
//  │          for 每个经过 a 的窗口 w（至多 20 个）:                        │
//  │              old ← w 的旧掩码（有我方子、无对方子）                    │
//  │              new ← old 把 a 对应的那一位打开                          │
//  │              counts[old] ← counts[old] - 1                           │
//  │              counts[new] ← counts[new] + 1                           │
//  │          Q[a] ← (Σ_k weights[k] × counts[k]) / 572                   │
//  │                                                                      │
//  │      return Q                                                        │
//  │                                                                      │
//  └──────────────────────────────────────────────────────────────────────┘
//
//  【版本说明】本内核实现的是 **v1 单视角（32 维）** 的打分。
//  v2 的特征是双视角 64 维（自己 32 + 对方 32），目前由 Python 实现；
//  Python 侧 kernel.py 会检测特征维度，维度不是 32 时自动走纯 Python。
//  因此本文件保留、可用，但不是 v2 的加速路径。
//
//  这个文件只做上面这一件事。为什么只做这一件：
//      Python 每次走子要评估约 100 个候选，每个候选要数 32 类窗口。
//      这段循环是整条训练链路里最热的代码（约 1.8 毫秒/手），
//      其余部分（规则、训练循环、评估、HTTP 服务）都是"调度"，
//      留在 Python 里更易读、易改、易写报告。
//
//  怎么被 Python 调用：
//      编译成动态库（Windows 上是 .dll），Python 用标准库 ctypes 加载。
//      ctypes 只认 C 的函数签名（ABI），所以：
//        · 函数必须用 extern "C" 声明，避免 C++ 的"名字修饰"（name mangling）
//        · 参数只能用 C 的基本类型和裸指针（不能用 std::vector / std::string）
//        · 内存全部由 Python 侧持有，C 函数只在调用期间借用，绝不保存指针
//
//  数据约定（和 Python 侧 kernel.py 严格对应）：
//      board    225 字节，按行优先排列：row * 15 + col
//               0 = 空，1 = 黑，2 = 白
//      player   1 或 2：这一手是谁在下（决定"我方 / 对方"）
//      moves    长度 2*count 的 int 数组，依次是 (row, col)
//      weights  32 个 float，对应 32 种窗口模式的权重
//      out      长度 count 的 float 数组，函数把每个候选的 Q 写进去
//
//  返回：
//      0   成功
//     -1   参数不合法（空指针、玩家不是 1/2、坐标越界等）
//
//  为什么用 float 而不是 double：
//      权重和分数都在 ±1 量级，float32 的精度（约 1e-7）远够用；
//      而 float 数组的内存只是一个 double 的一半，Python 侧转换也更快。
//      测试里断言"与纯 Python 实现差 < 1e-6"，覆盖了这点精度损失。
//
//  为什么编译时要加 -static：
//      MinGW 默认让 DLL 动态依赖 libstdc++ / libwinpthread。
//      那些 DLL 不在 Python 进程的搜索路径里，加载就会报
//      "Could not find module ... (or one of its dependencies)"。
//      加 -static 把运行库打进产物，DLL 才真正"拎包入住"。
// ============================================================================

#include <cstdint>   // uint8_t
#include <vector>    // 只在初始化时用；接口上不出现

namespace {

// ---------------------------------------------------------------------------
//  基本常量（与 Python 版 features.py 保持一致）
// ---------------------------------------------------------------------------
constexpr int SIZE = 15;            // 棋盘边长
constexpr int WINDOW = 5;           // 窗口长度（五子连珠）
constexpr int PATTERNS = 32;        // 5 位掩码 → 32 种模式
constexpr int CELLS = SIZE * SIZE;  // 225 个格子

// 归一化常数：Python 侧 g = f / 572，这里打分也除以 572，保持同一口径
constexpr float NORMALIZER = 572.0f;

// ---------------------------------------------------------------------------
//  窗口表：整个程序只建一次，之后只读
// ---------------------------------------------------------------------------
//
//  伪代码：
//      build_tables():
//          for 方向 in (右, 下, 右下, 右上):
//              for 起点 (row, col):
//                  如果从起点沿方向走 4 步会越界: 跳过
//                  记录一个新窗口（5 个格子的下标）
//                  让窗口里每一格都记住"我在这个窗口的第几位"
//
//  一个"窗口"是 5 个连续格子，可能是横、竖、两条斜线。
//  棋盘上共有 572 个这样的窗口。
//
//  Window.cells[i] 存的是第 i 格在 board 数组里的下标（0..224）。
struct Window {
    int cells[WINDOW];
};

//  "某个格子"被哪些窗口覆盖、在该窗口里是第几格。
//  落一子只会改变经过它的至多 20 个窗口，
//  所以打分时不需要重扫 572 个窗口，只改这 20 个（这就是增量更新）。
struct CellWindow {
    int window;  // 窗口编号（0..571）
    int slot;    // 该格在这个窗口里的位置（0..4）
};

// 全局只读表：572 个窗口 + 每格对应的窗口列表
std::vector<Window> g_windows;
std::vector<CellWindow> g_cell_windows[CELLS];

// 建立上面两张表。四个方向各扫一遍，凡"起点 + 4 步"不越界的就记一个窗口。
// 之所以能做成全局表：棋盘大小固定 15×15，规则不变，
// 它和"当前局面"无关，建一次就够。
void build_tables() {
    if (!g_windows.empty()) {
        return;  // 已经建过（多线程下第一次调用会各自看到空表，见文件末尾说明）
    }

    // 四个方向：右、下、右下、右上
    const int dirs[4][2] = {{0, 1}, {1, 0}, {1, 1}, {1, -1}};

    for (const auto& dir : dirs) {
        for (int row = 0; row < SIZE; ++row) {
            for (int col = 0; col < SIZE; ++col) {
                // 从 (row, col) 沿 dir 走 4 步，越界就说明这个起点不成窗口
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

                // 反向索引：每个格子记住"我落在哪些窗口的第几格"
                for (int i = 0; i < WINDOW; ++i) {
                    g_cell_windows[window.cells[i]].push_back({index, i});
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
//  算一个窗口的"掩码"
// ---------------------------------------------------------------------------
//
//  伪代码：
//      alive_mask(board, w, player, opponent):
//          mask ← 0
//          for i in 0..4:
//              v ← board[w.cells[i]]
//              if v == opponent: return -1     // 被对方堵死
//              if v == player:   mask |= (1 << i)
//          return mask
//
//  返回值：
//      >= 0   窗口里没有对方棋子。第 i 位为 1 表示第 i 格是我方棋子。
//      -1     窗口里有对方棋子 → 这个窗口永远成不了五 → 整窗作废。
inline int alive_mask(const uint8_t* board, const Window& window, int player, int opponent) {
    int mask = 0;
    for (int i = 0; i < WINDOW; ++i) {
        const int value = board[window.cells[i]];
        if (value == opponent) {
            return -1;  // 有对方子，整窗作废
        }
        if (value == player) {
            mask |= 1 << i;  // 第 i 格是我方子，置位
        }
    }
    return mask;
}

}  // namespace

// ============================================================================
//  对外接口：唯一被 Python 调用的函数
// ============================================================================
//
//  伪代码见文件头。这里再按"步骤"标一遍节奏：
//      ① 校验参数
//      ② 数基础窗口
//      ③ 对每个候选做增量更新 + 点积
//
//  extern "C" 的作用：
//      C++ 编译器会给函数名加修饰（比如 _Z26gomoku_score_candidates...），
//      而 ctypes 按 C 的裸名字查找。加 extern "C" 就禁止修饰。
// ============================================================================
extern "C" int gomoku_score_candidates(const uint8_t* board, int player,
                                       const int* moves, int count,
                                       const float* weights, float* out) {
    // ---- ① 参数校验：宁可返回错误，也不要越界读内存 ----
    if (board == nullptr || moves == nullptr || weights == nullptr || out == nullptr) {
        return -1;
    }
    if (player != 1 && player != 2) {
        return -1;
    }
    if (count <= 0) {
        return -1;
    }

    build_tables();  // 第一次调用时建表，之后是空转

    const int opponent = (player == 1) ? 2 : 1;

    // ---- ② 数一遍"落子前"的窗口，得到 32 个基础计数 ----
    //  base[m] = 掩码恰为 m 的窗口有多少个（不含对方的窗口）
    int base[PATTERNS] = {0};
    for (const auto& window : g_windows) {
        const int mask = alive_mask(board, window, player, opponent);
        if (mask >= 0) {
            ++base[mask];
        }
    }

    // ---- ③ 逐个候选：增量更新 + 点积 ----
    for (int i = 0; i < count; ++i) {
        const int row = moves[2 * i];
        const int col = moves[2 * i + 1];
        if (row < 0 || row >= SIZE || col < 0 || col >= SIZE) {
            return -1;
        }
        const int cell = row * SIZE + col;

        // 复制一份基础计数：每个候选都要一份独立的局部计数
        // （32 个 int 很小，复制比重新扫 572 个窗口便宜得多）
        int counts[PATTERNS];
        for (int k = 0; k < PATTERNS; ++k) {
            counts[k] = base[k];
        }

        // 只有经过 cell 的窗口会变：
        //   旧掩码 old_mask 的计数 -1，新掩码 old_mask | (1<<slot) 的计数 +1
        for (const auto& entry : g_cell_windows[cell]) {
            const int old_mask = alive_mask(board, g_windows[entry.window], player, opponent);
            if (old_mask < 0) {
                continue;  // 该窗口已被对方堵死，落子也救不回来
            }
            const int new_mask = old_mask | (1 << entry.slot);
            --counts[old_mask];
            ++counts[new_mask];
        }

        // Q = (w · f) / 572，与 Python 的归一化口径一致
        float score = 0.0f;
        for (int k = 0; k < PATTERNS; ++k) {
            score += weights[k] * static_cast<float>(counts[k]);
        }
        out[i] = score / NORMALIZER;
    }

    return 0;
}

// ============================================================================
//  线程安全说明（给以后想并行的人）
// ============================================================================
//  build_tables() 的懒初始化不是线程安全的：两个线程同时第一次调用，
//  可能各自建一份表、同时写全局 vector，导致未定义行为。
//  当前用法是"单进程、单线程调用"，没有问题。
//  若将来要并行，用 std::once_flag 包一层初始化即可，
//  g_windows 建成后只读，多线程同时读是安全的。
