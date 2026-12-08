# Gomoku DP · v1

> English version: [README-en.md](README-en.md)

> **版本：v1.0（已冻结，不再修改）**
> 本目录是 v1 的完整快照：代码、测试、素材、实验数据、论文都在这里。
> v2 的工作在仓库根目录另开，见 [../README.md](../README.md)。

> 一个从零写起的五子棋 AI：**α-β 搜索 + 精确残局动态规划**。
> 前后端分离，能下完一整局，**赢过写它的人**。

---

## 现在能做什么

- 浏览器里下棋，**可以选执黑或执白**（执白时电脑先走）
- 电脑约 **0.45 秒**出一步（1 秒预算内）
- 会堵活三、冲四；**残局 ≤10 个空位时直接算出真值**（必胜/必败/和棋）
- **79 个自动化测试**，规则、搜索、接口、残局全都有

---

## 快速开始

**Windows：双击 `launch.cmd`**（会自动清掉占用端口的旧进程），然后浏览器 **Ctrl + F5**。

**macOS / Linux**（需要 Python 3.10 以上）：

```bash
chmod +x launch.sh
./launch.sh
```

按 `Ctrl + C` 停止。

手动启动：

```powershell
python src\gomoku_dp\server.py
python -m http.server 5173 --directory web --bind 127.0.0.1
# 打开 http://127.0.0.1:5173
```

---

## 目录

```text
v1/
├─ src/gomoku_dp/     引擎（game / evaluate / search / endgame / server）
├─ tests/             79 个测试
├─ web/               前端（canvas 棋盘，不判断规则）
├─ scripts/           实验与基准脚本（match.py / bench_win.py / check_demos.mjs）
├─ docs/              计划书、技术债
├─ available_material/ 教学与 Pre 素材（专题页、卡片、实验、日志）
├─ launch.cmd           Windows 一键启动
└─ launch.sh            macOS / Linux 一键启动
```

---

## 算法一览

| 组件 | 做法 | 关键数字 |
|---|---|---|
| **估值** | 572 个 5 格窗口，权重 `(0,1,10,200,20000,1000000)` | 约 366 µs 一次 |
| **搜索** | negamax + α-β 剪枝 | 剪枝把 601 节点压到 72 |
| **深度** | 默认 2 层；给了时间预算就迭代加深 | 1 秒预算实际约 0.45 秒、3 层 |
| **候选** | 棋子周围 1 格 → 致命点强制纳入 → 排序 → 配额 | 池子 100+，实用 8~24 个 |
| **残局** | 空位 ≤10 时穷举 + 记忆化 | 最坏 2180 个局面 / 18 ms |
| **置换表** | Zobrist 哈希 + 只存精确值 | 默认关闭（实测无收益） |

---

## 验证

```powershell
python -m pytest -q                 # 79 passed
node scripts/check_demos.mjs        # 14 个演示页不白屏
python scripts/match.py --openings 10   # 20 局对局实验
```

**一组实验结论**（详见 `available_material/experiments/`）：

> 深度 2 对深度 3，20 局 **12 : 8**——**加深没有变强**。
> 而且黑棋赢了 18/20：先手优势压倒一切，必须先按颜色拆开看。

---

## 素材

`available_material/` 里是为 Pre 准备的东西：

| 目录 | 内容 |
|---|---|
| `html/` | 7 篇交互专题页（中英各一版）：搜索树、棋盘演示、估值、α-β、残局 DP、置换表、哈希与下界 |
| `cards/` | 原理卡片 |
| `experiments/` | 实验原始数据与分析 |
| `presentation/` | 可直接搬上 PPT 的成稿 |
| `notes/` | 开发日志（54 条，中英） |

---

## 已知短板

写在 [docs/tech-debt.md](docs/tech-debt.md) 里，共 5 条，例如：

- 候选只看周围 1 格（会漏远处的棋）
- 时间上限是"软的"（400 ms 预算可能跑成 489 ms）
- 估值分不清活三与眠三（只差 2.6 倍）

---

## 路线图

- [ ] 棋型表 A/B 实验（换估值，而不是加深）
- [ ] 多线程服务（Pre 现场几个人同时下）
- [ ] Pre 讲稿与 Q&A
