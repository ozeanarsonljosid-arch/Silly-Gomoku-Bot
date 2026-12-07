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

## 评估函数的已知短板（待改进）

当前评估（[src/gomoku_dp/evaluate.py](src/gomoku_dp/evaluate.py)，方案 A：窗口计分）只数"窗口里有几颗子"，
**分不清棋型**。下面这些情况它都会低估或高估。先记在这里，第 6 关做棋型匹配（方案 B）时逐条处理：

- **活四未堵 ≈ 已输。** 黑棋落下活四（两端都空）后，白棋只能堵一头，另一头下一手就成五。
  静态评估只给它一个有限的分数，实际上已经是"必死"——**除非白棋自己有一手能先成五**。
- **双活三。** 两个活三同时存在，通常防不胜防，实际接近必胜；评估只会把两个三简单相加。
- **活三 + 冲四相连（四三组合）。** 一个方向逼你堵四，另一个方向成五，静态分数体现不出来。
- **中间间断的三（跳三，如 `●●○●`）。** 窗口计分会把它拆成"两个窗口各 2 颗"，低估威胁。
- **眠三与活三不分。** `×●●●○` 和 `○●●●○` 分数接近，实际威胁差一个数量级。

这些短板正是"评估函数是直觉、搜索负责纠错"的原因：深度足够时，搜索能看到活四之后的必死；
但落在搜索边界（horizon）上的活四，仍然会被低估——这正是第 7 关要分析的 horizon effect。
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
