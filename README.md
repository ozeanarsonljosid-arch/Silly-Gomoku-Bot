# Gomoku DP

课程项目：五子棋 AI + 精确残局动态规划。

## 目标

- **全盘 AI**：depth-limited minimax / Alpha-Beta，明确表述为 finite-horizon approximate DP。
- **残局精确解**：剩余空位较少时，用记忆化反向归纳求出必胜 / 必败 / 和棋。
- **对比实验**：分析近似搜索与精确 DP 的分歧、horizon effect，以及深度 / 时间 / 棋力的关系。

## 目录

```text
gomoku-dp/
├─ docs/        设计、实验记录、报告材料
├─ src/         引擎、搜索、评估、UI
├─ tests/       规则测试、搜索测试、perft 类测试
├─ .editorconfig
├─ .gitattributes
├─ .gitignore
└─ README.md
```

## 技术路线（草案）

1. 15×15 自由五子棋，先不做禁手。
2. Negamax + Alpha-Beta + 迭代加深 + 置换表。
3. 候选点生成 + 棋型评估（五连、活四、冲四、活三、眠三）。
4. 剩余空位 ≤ 12 时切换到精确 WDL 求解器。
5. 固定测试集与基准局面，记录节点数、耗时、胜率和分歧案例。

## 文档

- [项目计划 v0.2 · 中文版（PDF）](docs/Gomoku-DP-项目计划-v0.2-中文版.pdf)
- [Project Plan v0.2 · English (PDF)](docs/Gomoku-DP-Project-Plan-v0.2-English.pdf)
- [中文版 LaTeX 源文件](docs/project-plan-zh.tex)
- [English LaTeX source](docs/project-plan-en.tex)

计划不含人员分工，只保留范围、架构、模块边界、时间线、测试与实验设计。

## 开发

技术栈待定（JavaScript / TypeScript 或 Python）。确定后在此补充启动方式。

## Git

- 主分支：`main`
- 首次提交：项目脚手架
- 提交信息建议使用 Conventional Commits：`feat:`, `fix:`, `docs:`, `test:`, `chore:`

## 状态

项目初始化阶段；项目计划 v0.2 中英文版已生成，不含人员分工，等待课程约束确认。
