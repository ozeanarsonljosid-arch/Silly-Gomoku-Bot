# 决策记录（ADR）

> 一条决策一个小节，只追加不删除。改主意就新加一条，写清"推翻了哪条、为什么"。
> 图（[architecture.html](architecture.html)）解释"长什么样"，本文件解释"为什么"。

---

## D1 · 依赖方向：core ← bots ← arena

- **日期**：2026-12-08
- **选项**：① 引擎直接持有 bot ② 三个模块单向依赖
- **选择**：②
- **理由**：v1 的 `server.py`、`match.py`、`sanity.py` 三处各自 `new Searcher(...)`，
  换一种 bot 要改三个地方，这是"牵一发动全身"的根源。
- **代价**：跨模块调用要经过接口，多一层间接。

---

## D2 · 目录结构：六个顶层目录 + MAP.md

- **日期**：2026-12-08
- **选择**：`docs / skills / src / tests / runs / available_material`，加根目录三个文件
- **理由**：v1 后期同时存在十个概念（src/tests/scripts/docs/available_material/experiments/notes/paper/cards/presentation），
  作者原话"改着改着就变成看不懂的样子了"。
- **规则**：新增目录必须同步 `MAP.md` 一行（见 [skills/07-结构](../skills/07-结构.md)）。
- **代价**：`data/` 暂不单独建，训练数据先放 `runs/` 里。

---

## D3 · 文档分工：图 + 决策记录

- **日期**：2026-12-08
- **选项**：① 只写 `architecture.md` ② 只画 HTML 图 ③ 图 + 决策记录
- **选择**：③
- **理由**：HTML 在 git 里无法逐行 diff，且图会随代码腐烂；但作者确实会看图、不会读长文。
  图的优势是"一眼看懂结构"，决策记录的优势是"三个月后仍能追溯为什么"。
- **代价**：两份文件要保持同步；图里标注"截至哪个 commit 有效"。

---

## D4 · 环境可复现：pyproject + uv.lock

- **日期**：2026-12-08
- **选项**：① 只写 `requirements.txt` ② 用 `uv` 管理 ③ 不用管
- **选择**：②（`pyproject.toml` 声明依赖，`uv lock` 生成 `uv.lock`，`uv sync` 安装）
- **理由**：本机已有 uv 0.12.17；锁文件能保证"换台电脑、半年后"仍是同一套版本。
- **代价**：需要装 uv；不装的人得手动 `pip install`。

---

## 待定（还没决策，不要按它写代码）

| # | 问题 | 选项 | 当前倾向 |
|---|---|---|---|
| P1 | `Bot.choose` 拿可变 `Game` 还是不可变快照 | A 可变 / B 不可变 / C 都给 | B |
| P2 | `core.play` 返回新局面，还是原地 `play/undo` | 见 P1 的选择 | 待定 |
| P3 | 棋谱是否记录每步搜索统计（节点数、深度、分数） | 记 / 不记 | 待定 |
