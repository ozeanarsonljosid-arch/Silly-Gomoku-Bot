# rl · 三个独立实验

**每个部分是一个独立小程序：自己的代码、自己的端口、自己的启动器。**
主产品（15×15 对弈，`v2/launch.cmd`，端口 8000）不认识这个目录。

| 部分 | 启动器 | 端口 | 状态 |
|---|---|---|---|
| 五 · 3×3 表格 Q | `tabular/launch.cmd` | 8100 | ✅ 可用 |
| 六 · 15×15 线性权重 | `linear/launch.cmd` | 8200 | ⬜ 占位 |
| 七 · 神经网络 | `network/launch.cmd` | 8300 | ⬜ 占位 |

## 启动

```powershell
# 表格沙盘（部分五）
双击 v2\src\gomoku_v2\rl\tabular\launch.cmd
浏览器打开 http://127.0.0.1:8100/

# 部分六、七：占位，双击只提示"尚未实现"
```

命令行等价写法：

```powershell
cd v2
$env:PYTHONPATH = "src"

# 启动沙盘页面
uv run python -m gomoku_v2.rl.tabular.server

# 训练 N 局并保存参数（runs/rl/tabular/<时间戳>/；默认 10000 局）
uv run python -m gomoku_v2.rl.tabular.train

# 训练规模曲线：500 / 2000 / 10000 / 30000 各评估一次
uv run python -m gomoku_v2.rl.tabular.scaling

# 评估：训练前 vs 训练后，对随机玩家
uv run python -m gomoku_v2.rl.tabular.evaluate --games 500
uv run python -m gomoku_v2.rl.tabular.evaluate --run runs/rl/tabular/<时间戳> --games 500
```

## 边界（由测试守）

- `rl/` 里**不许** import `gomoku_v2.core / bots / arena / server`
- 产品里**不许**出现 `gomoku_v2.rl`
- 每部分必须有 `launch.cmd`（`tests/test_architecture.py` 检查）

**与产品的对接方式不是 import，而是文件契约：**

```
rl/linear  训练 → runs/linear/weights.json → bots/LinearPlayer 读取并下棋
rl/network 训练 → runs/network/net.pt      → bots/NetPlayer 读取并下棋
```

详见 `docs/decisions.md` 的 D11 / D12 / D13。

## 训练量参考（实测，评估 500 局、seed=7）

| 训练局数 | 参数条目 | 对随机胜率 | 负率 |
|---|---|---|---|
| 500 | 2275 | 56.0% | 29.6% |
| 2000 | 5869 | 73.6% | 16.8% |
| 10000 | 11022 | 86.2% | 6.6% |
| 30000 | 13123 | 85.4% | 2.4% |
| 60000 | 14152 | 90.8% | 1.0% |

**结论：500 局只覆盖 3×3 状态空间的 1.3%，远远不够；默认改成 10000 局。**
