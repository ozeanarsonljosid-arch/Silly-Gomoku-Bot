# v2 · 可替换的 bot + 自博弈框架

> **状态（2026-12-09）**：产品侧核心已实现（15×15 对弈、棋谱、统计、v1 基线、回归棋谱）；
> 学习侧完成 3×3 表格 RL 沙盘；15×15 的权重学习与网络是下一段。
> 目录与规矩见 [MAP.md](MAP.md)；决策见 [docs/decisions.md](docs/decisions.md)；
> 分步计划见 [docs/Plan/步骤总表.md](docs/Plan/步骤总表.md)。

---

## v2 想解决什么

v1 的棋力没有问题，问题在**边界**：

- bot 硬编码在三处（`server.py`、`match.py`、`sanity.py`），换一种 bot 要改三个地方；
- 两个 bot 不能并行自博弈（`Game` 是可变单例）；
- 没有棋谱落盘，出了问题只能靠人肉对局发现。

v2 的第一目标是**"任意两个 bot 能对局、能记录、能被评测"**，而不是"更强"。

---

## 两个可启动的东西

| 启动器 | 端口 | 是什么 | 代码位置 |
|---|---|---|---|
| `launch.cmd` | 8000 | 15×15 人机对弈（对 v1 引擎），带棋谱与统计 | `src/gomoku_v2/` + `web/` |
| `src/gomoku_v2/rl/tabular/launch.cmd` | 8100 | 3×3 表格 RL 沙盘（部分五） | `src/gomoku_v2/rl/tabular/` |
| `rl/linear/launch.cmd` | 8200 | 15×15 线性权重（部分六，占位） | `rl/linear/` |
| `rl/network/launch.cmd` | 8300 | 神经网络（部分七，占位） | `rl/network/` |

**两者互不依赖**：主服务不 import `rl`，`rl` 也不 import 主服务。
`tests/test_architecture.py` 双向检查这条边界。

---

## 怎么跑

```powershell
cd v2
uv sync                  # 首次
uv run pytest            # 目前 119 个测试

# 15×15 人机对弈
双击 launch.cmd          # 或：$env:PYTHONPATH="src"; uv run python -m gomoku_v2.server

# 3×3 表格 RL 沙盘（部分五）
双击 src/gomoku_v2/rl/tabular/launch.cmd
# 或：$env:PYTHONPATH="src"; uv run python -m gomoku_v2.rl.tabular.server
```

**命令行工具：**

```powershell
uv run python scripts/batch.py 100    # 跑 100 局随机对局，落盘并打表
uv run python scripts/stats.py        # 最近一次的统计表
uv run python scripts/regress.py      # 20 条回归棋谱（对 v1）
uv run python scripts/match.py 100    # v1 对随机 100 局
```

---

## 三层结构

```
core ← bots ← arena        正式产品
rl                        3×3 实验沙盘（自成一体）
server                    只做传输，不认识业务细节
```

**同一件事只有一处实现**：打表用 `arena/stats.format_table`，
沙盘状态用 `rl/service.py`，路由用各自的 `routes.py`。

---

## 运行产物放哪

```
runs/product/<时间戳>/games.jsonl      产品对局棋谱（scripts/batch.py、match.py、smoke.py）
runs/rl/tabular/<时间戳>/qtable.json   部分五训练参数（rl/tabular/train.py）
runs/rl/linear/ ...                    部分六（将来）
runs/rl/network/ ...                   部分七（将来）
```

**目录结构与代码结构一一对应；`runs/` 下只提交 `.gitkeep`，具体数据不进 git。**

---

## 可选：编译 C++ 加速内核

```powershell
# 需要 g++（MinGW/UCRT64）
powershell -ExecutionPolicy Bypass -File native\build.ps1
```

**产物 `native/gomoku_kernel.dll` 不入库；没有它时自动退回纯 Python。**
