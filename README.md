# Gomoku DP

> English version: [README-en.md](README-en.md)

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

## 评估函数：现状与短板

搜索用的是 `evaluate_patterns()`：5 格窗口 + **威胁权重** `0 / 1 / 10 / 200 / 20000 / 1000000`。
关键在于 **4 子窗口值 20000**（下一步就成五），所以跳三、跳四会自然被算进分数里。

**已经解决的：**

- 冲四 / 跳四（`●●●○●`、`●●○●●`）会被当作"一手成五"的威胁，分数 2 万级
- 活四（两端都空）约 4 万，是冲四的两倍
- **实测行为**：白棋活三或跳三时，黑棋会去堵（`tests/test_search.py` 有两个测试盯着）

**还没解决的：**

- **活三 vs 眠三只差 2.6 倍**（真正的棋型表能拉开 10 倍）
- **组合威胁没有单独加权**：双活三、四三组合、双四，目前只是两个威胁相加
- **长连**（六子以上）没有单独判定

第 6 关要做真正的棋型表（`011110` 这种字符串匹配 + 组合威胁），并**用胜率证明它更强**，而不是靠"看起来更聪明"。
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

Pre 素材单独放一个库：[available_material/](available_material/README.md)

- [开发日志](available_material/notes/开发日志.md) —— 每步一小段，含数字、踩坑、可引用的话
- [搜索树 α-β 动画](available_material/html/01-搜索树动画.html) —— 双击打开，12 步演示剪枝
- [原理卡片](available_material/cards/01-胜负判定.md)

## 每一步的汇报格式

每完成一小步，按这五段汇报：

1. **做了什么** —— 一句话说清这一小步
2. **改了哪里** —— 文件 + 行数，新增 / 修改 / 删除分开列
3. **你要看哪里** —— 具体到文件与行号，以及看的时候要问自己什么问题
4. **你能学到什么** —— 3 到 5 个可以复述出来的知识点
5. **更新开发日志** —— 往 [available_material/notes/开发日志.md](available_material/notes/开发日志.md) 追加一条

验收标准永远是一条能跑的命令，不是一个形容词。

## 运行

**最简单：双击项目根目录的 [`启动.cmd`](启动.cmd)。** 它会开两个窗口（后端 8000、前端 5173）并自动打开浏览器。关掉那两个窗口 = 停止。

想手动启动就两个终端、两个端口。**前端和后端互不依赖**，可以只开一个。

**终端 1 · 前端（5173）**

```powershell
python -m http.server 5173 --directory web --bind 127.0.0.1
```

浏览器打开 <http://127.0.0.1:5173> → 应该看到一个 15×15 空棋盘。

**终端 2 · 后端（8000）**

```powershell
python src\gomoku_dp\server.py
```

浏览器打开 <http://127.0.0.1:8000/health> → 应该看到 `{"ok": true, ...}`。

**测试**

```powershell
python -m pytest -q        # 后端：规则、接口
node --test tests/js       # 前端：坐标换算等纯函数
node scripts/check_demos.mjs   # 演示页：假 DOM 跑一遍，确认不是白屏
```

接口约定（唯一真源）：[docs/api/openapi.yaml](docs/api/openapi.yaml)

## 开发

技术栈：Python 后端 + 原生网页前端（不引入 Node、不做打包）。

## Git

- 主分支：`main`
- 提交信息使用 Conventional Commits：`feat:`, `fix:`, `docs:`, `test:`, `chore:`
- 每个 commit 的说明里写一行验证命令与结果

## 状态

第 1 关「搭台子」进行中：后端心跳 ✅、前端空棋盘 ✅。下一步：接口契约 + 点击落子。
