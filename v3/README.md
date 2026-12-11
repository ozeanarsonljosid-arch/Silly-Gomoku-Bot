# v3 · 只做 linear

> v2 能打，但读不动。v3 的目标不是功能更多，而是**一个人一晚上能读完**。

## 一句话目标

用 64 维双视角线性评估 + 自写搜索，在网页上和人下五子棋；
学习部分作为独立实验，能用一条命令复现。

## 三条铁律

1. **一条主链**：web → players → search → model → features → board，不许有第二条。
2. **一个文件一件事**，单文件不超过 200 行；名字就是职责，不需要先看文档。
3. **没有"产品 vs 实验室"的墙**：v3 只有一个包，训练和产品用同一个 model.py。

## 目录

```
v3/
├── src/gomoku3/          源码（就这一个包）
│   ├── board.py          棋盘 + 规则 + 判胜
│   ├── features.py       64 维双视角特征
│   ├── model.py          64 个权重：打分 / 存取
│   ├── search.py         negamax + αβ + 置换表 + 迭代加深 + 根抽样
│   ├── players.py        RandomPlayer / LinearPlayer
│   ├── play.py           一局、多局、记录（原 arena 的全部）
│   ├── train.py          自博弈 + 更新 + 评估
│   ├── baseline.py       可选：对 v1 的适配器（不复制 v1）
│   ├── kernel/           可选：C++ 打分内核
│   └── web/              网页（server + 静态页）
├── tests/                每个模块一个测试文件
├── scripts/              训练 / 对局 / 基准 的入口
├── data/weights/         入库的默认权重
├── runs/                 产物（不入库）
└── docs/                 架构、公式、实验记录
```

## 快速开始

```powershell
cd v3
$env:PYTHONPATH = "src"
uv run pytest -q
```

重新编译模型 PDF（会自动清理中间文件）：

```powershell
powershell -ExecutionPolicy Bypass -File docs\build.ps1
```

**入库规则：** `docs/` 只提交 `.tex` 与 `.pdf`；`*.aux/*.log/*.out` 和预览 `*.png` 不入库。

## 现在到哪了

- [x] 目录骨架（只有说明，没有实现）
- [x] 模型说明书（docs/02-模型.md）
- [x] 模型文档 PDF（docs/02-model.pdf，8 页，xelatex 编译）
- [ ] board.py
- [ ] features.py / model.py
- [ ] search.py / players.py / play.py
- [ ] web
- [ ] train.py
- [ ] kernel（可选）
