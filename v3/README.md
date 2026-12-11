# v3 · 只做 linear，但做成"模型服务"

> v2 能打，但读不动。v3 的目标是**一个人一晚上能读完**，
> 同时留出"换模型"的接口：像大模型 API 那样，一个环境挂几个模型。

## 一句话目标

```
env（棋盘规则）+ models（只打分）+ engine（搜索/抽样）
+ players（下棋的人）+ api（按 id 调用）
```

网页上和人下五子棋；换模型只改 id，不改游戏循环。

## 当前状态

```
部分六：已收束（强化学习实验停止）
结论：表示修复 + 搜索有效；线性 + MC + 强先验的学习未能稳定超过先验
详见：docs/部分六总结.md
```

## 三条铁律

1. **一条主链**：web/api → players → engine → models → env，不许有第二条。
2. **一个文件一件事**，单文件 ≤200 行；名字就是职责。
3. **模型/引擎/玩家分开**：模型只出分数，搜索/抽样只写一次，玩家最外层。

## 已定决策

- **D1**：`Player.choose(position)` 是最外层协议；游戏循环不认模型。
- **D2**：`Model.evaluate(board, player, moves)` 只负责打分。
- **D3**：`RandomPlayer` 没有模型；不做"全 0 分的假模型"。

## 目录

```
v3/
├── src/gomoku3/
│   ├── env/              棋盘、规则、候选点
│   ├── models/           Model 协议 + linear（+ 以后的 network）
│   ├── engine/           护栏、搜索、抽样
│   ├── players/          Player 协议 + Agent / Random / Human
│   ├── play.py           一局、多局、记录
│   ├── registry.py       id → Player 工厂
│   ├── train/linear.py   只训练线性模型
│   ├── api/              HTTP 入口 + 请求格式
│   └── web/              静态前端
├── tests/                每个模块一个测试文件
├── scripts/              训练 / 对局 / 基准入口
├── data/models/          入库的模型（manifest + weights）
├── runs/                 产物（不入库）
└── docs/                 架构、模型、实验记录
```

## 快速开始

```powershell
cd v3
$env:PYTHONPATH = "src"
uv run pytest -q
```

训练（自博弈 + 早停）：

```powershell
cd v3
uv run python scripts/train_linear.py --games 1200 --alpha 0.001 `
    --snapshot-every 200 --eval-games 100 --accept-games 300 --seed 42
```

打开网页（人机对弈）：

```text
双击 v3\launch.cmd
（或命令行：v3\launch.cmd 8001 换端口）
```

启动后会自动打开 `http://127.0.0.1:8000/`；没打开就手动访问。
页面里可以选**执黑（先手）或执白（后手）**；执白时电脑先下。
如果提示端口被占用，关掉旧窗口或换端口：`launch.cmd 8001`。

重新编译模型 PDF（自动清理中间文件）：

```powershell
powershell -ExecutionPolicy Bypass -File docs\build.ps1
```

## 训练实验

- 自博弈（α=0.001）：对起点 55.3%，已晋升为 `v3-trained-01`
- 强老师陪练（100ms/4层）：**失败**（全负信号 → 0/300）
- 强老师 + ε=0.2：对局有输有赢，但仍 **0%**（终局回填误伤）

## 可选模型

| id | 说明 | 评估 |
|---|---|---|
| **`linear-v3-default`** | 起点权重（v1 对称初值，未训练） | `eval: null` |
| **`v3-trained-01`** | α=0.001、1200 局训练后的权重 | 对起点 **55.3%**（664/1200） |
| `random` | 随机玩家 | — |

网页下拉框里可以直接切换；默认仍是 `linear-v3-default`。

## 人机对局记录

网页上每一步都会写到：

```
v3/runs/human_games/<日期>/<game_id>.jsonl
```

每行一步：你下哪、电脑下哪、之后棋盘、状态。

看一局：

```powershell
cd v3
uv run python scripts/show_human_game.py runs\human_games\<日期>\<game_id>.jsonl
```

**要排查"诡异局面"时，把那个 jsonl 的路径发我即可。**
（`runs/` 不入库，记录只在本机。）

**入库规则：** `docs/` 只提交 `.tex` 与 `.pdf`；`*.aux/*.log/*.out` 和预览 `*.png` 不入库。

## 现在到哪了

- [x] 目录骨架（env / models / engine / players / api）
- [x] 架构文档（docs/01-架构.md）
- [x] 模型说明书（docs/02-模型.md + PDF）
- [x] env/board.py + candidates.py
- [x] models/linear（features + model + kernel）
- [x] engine（guard / search / decode）
- [x] players（Agent / Random；Human 待写）
- [x] play.py；registry.py 待写
- [x] api + web（人机对弈可玩）
- [x] train/linear.py（自博弈 + 早停；首轮 55.3% vs 起点）
- [x] 与 v2 的对局验证（12 局 8 胜，见 docs/实验记录/）
- [x] kernel（可选，C++ dual 已编译）
