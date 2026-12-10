# reports · 部分六实验记录

**这里提交进 git；大文件（棋谱、权重）在 `v2/runs/rl/linear/`，不进 git。**

命名：`YYYY-MM-DD-<内容>.md`（可选同名 `.json` 存原始数字）。

## 模板

```markdown
# 实验：<一句话>

- 日期：
- commit：
- 假设：改了 X，Y 指标会上升
- 配置：games=…, 训练 ε=0.2→0.01（退火）, 对局 ε=0, alpha=…, 初值=…, 候选=半径3+中心开局, 评估局数=…, seed=…
- 结果：| 设置 | 胜率 | 负率 | 和率 |
- 结论句：（含样本量，例如"各 500 局下，胜率从 42% 升到 56%"）
- 曲线图：`curve_error.png`（优化曲线）+ `curve_eps.png`（退火曲线），横轴同为局数
- 复现：`uv run python -m gomoku_v2.rl.linear.scaling`
```

## 已有实验

- 2026-12-10 [对手类型对训练信号的影响](2026-12-10-opponent-signal.md)：random 全胜退化；frozen/weak 产生负样本
- 2026-12-10 [训练曲线](2026-12-10-curves.md)：误差先升后稳（对手变强），ε 单调下降