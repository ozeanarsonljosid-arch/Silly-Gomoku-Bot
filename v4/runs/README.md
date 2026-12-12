# v4/runs —— 实验产物目录

这个目录被 git 忽略，只保留本 README。

每个实验目录通常包含：

| 文件 | 作用 |
|---|---|
| `weights.pt` | 纯模型参数；网页/推理用 |
| `checkpoint.pt` | 参数 + 优化器；续训用 |
| `config.json` | 这次实验的超参数 |
| `history.json` | 逐轮 / 逐 epoch 指标 |
| `summary.json` | 最终汇总、路径、用时 |

---

## 顶层目录

| 目录 | 内容 |
|---|---|
| `experiments/` | 最早 P7 单轮实验（p7-smoke、p7-full） |
| `iterative/` | B 迭代训练、10 模拟、300 模拟实验 |
| `pretrain/` | v3 老师蒸馏 |
| `katago/` | KataGo 监督预训练（reference） |
| `katago_rl/` | KataGo reference + KL 自博弈 |
| `scaling/` | 搜索模拟数 scaling 的 JSON |
| `human_games/` | 旧版人机棋谱；已迁移到 `v4/humanplay/` |
| `_test/` | 测试临时目录，通常为空 |
| `ozean-selfplay-*` | 并行测试残留，可忽略/删除 |

---

## 当前最重要的权重

| 用途 | 路径 |
|---|---|
| 网页默认（s800 包） | `runs/katago_rl/large-kl02-s800/weights.pt` |
| 100 局实验（c100 包） | `runs/katago_rl/c-100x800/weights.pt` |
| Frozen reference | `runs/katago/ref-large-20x1000/weights.pt` |
| 60k reference | `runs/katago/ref-20x4000/weights.pt` |
| v3 蒸馏 | `runs/pretrain/v3-teacher/weights.pt` |

---

## `weights.pt` 和 `checkpoint.pt` 的区别

```
weights.pt     = 模型参数，约 246 KB（60k）/ 2.43 MB（603k）
checkpoint.pt  = 参数 + Adam 状态，约 742 KB / 7.28 MB
```

**网页只需要 `weights.pt`。**

---

## 人机棋谱现在在哪里

```
v4/humanplay/<package_id>/*.json
```

**每个模型包一个独立目录。**

---

## 一句话

```
runs/ 是实验产物；
packages/ 是网页可选的模型包索引；
humanplay/ 是每个包的人机棋谱。
```
