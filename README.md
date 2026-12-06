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

唯一现行计划是 **v0.3**，中英各一套，每套三种格式：

| | Markdown（改这版） | PDF（给人看） | LaTeX 源 |
|---|---|---|---|
| 中文 | [Plan.md](docs/Plan.md) | [Plan.pdf](docs/Plan.pdf) | [Plan.tex](docs/Plan.tex) |
| English | [Plan-en.md](docs/Plan-en.md) | [Plan-en.pdf](docs/Plan-en.pdf) | [Plan-en.tex](docs/Plan-en.tex) |

重新生成 PDF（两遍，交叉引用才正确）：

```powershell
xelatex docs/Plan.tex;    xelatex docs/Plan.tex
xelatex docs/Plan-en.tex; xelatex docs/Plan-en.tex
```

旧版 v0.2 已移除；如需回看，历史在 tag `v0.2-plan`。

## 每一步的汇报格式

每完成一小步，按这四段汇报：

1. **做了什么** —— 一句话说清这一小步
2. **改了哪里** —— 文件 + 行数，新增 / 修改 / 删除分开列
3. **你要看哪里** —— 具体到文件与行号，以及看的时候要问自己什么问题
4. **你能学到什么** —— 3 到 5 个可以复述出来的知识点

验收标准永远是一条能跑的命令，不是一个形容词。
## 开发

技术栈：Python 后端 + 原生网页前端（不引入 Node）。启动方式见计划第 1 关，代码落地后补到本节。

## Git

- 主分支：`main`
- 提交信息使用 Conventional Commits：`feat:`, `fix:`, `docs:`, `test:`, `chore:`
- 每个 commit 的说明里写一行验证命令与结果

## 状态

计划 v0.3 定稿；代码尚未开始。下一步：第 1 关「搭台子」。
