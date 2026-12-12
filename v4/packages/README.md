# v4/packages —— 模型包注册表

`packages/` 只放元数据，不复制权重。

```
packages/
├── packages.json        # 包的顺序
├── s800/package.json
├── c100/package.json
├── ref-large/package.json
└── v3-teacher/package.json
```

---

## 当前包

| id | 名称 | 权重 | 模拟 | VCF |
|---|---|---|---|---|
| `s800` | s800 · 10 局自博弈 | `runs/katago_rl/large-kl02-s800/weights.pt` | 600 | ✅ |
| `c100` | c100 · 100 局自博弈 | `runs/katago_rl/c-100x800/weights.pt` | 600 | ✅ |
| `good-student-80k` | good-student · 80k 纯蒸馏 | `runs/katago/good-student-80k/weights.pt` | 600 | ✅ |
| `good-student-200k` | good-student · 200k 纯蒸馏 | `runs/katago/good-student-200k/weights.pt` | 600 | ✅ |
| `good-student-500k` | good-student · 500k 全量蒸馏 | `runs/katago/good-student-500k/weights.pt` | 600 | ✅ |
| `gs80-c100` | gs80 + c100 自博弈 | `runs/katago_rl/gs80-c100/weights.pt` | 600 | ✅ |
| `c200` | c200 · 200 局自博弈（实验） | `runs/katago_rl/c-200x800/weights.pt` | 600 | ✅ |
| `ref-large` | ref-large · 仅 KataGo 预训练 | `runs/katago/ref-large-20x1000/weights.pt` | 600 | ✅ |
| `v3-teacher` | v3-teacher · 早期蒸馏 | `runs/pretrain/v3-teacher/weights.pt` | 600 | ❌ |

**网页默认选第一个包 `s800`。**

---

## package.json 字段

```json
{
  "id": "s800",
  "name": "KataGo + KL（800 自博弈）",
  "description": "603k 大模型；800 自博弈；600 实战模拟；VCF",
  "weights": "runs/katago_rl/large-kl02-s800/weights.pt",
  "simulations": 600,
  "use_guard": true,
  "use_vcf": true
}
```

| 字段 | 含义 |
|---|---|
| `weights` | 相对 `v4/` 的权重路径 |
| `simulations` | 这个包每步 MCTS 模拟数 |
| `use_guard` | 是否启用战术护栏 |
| `use_vcf` | 是否启用连续冲四 |

---

## 每个包的人机棋谱

```
v4/humanplay/<package_id>/*.json
```

例如：

```
humanplay/s800/20261212-031654-15604865.json
```

---

## 新增一个包

1. 把权重放到 `runs/...`；
2. 创建 `packages/<id>/package.json`；
3. 把 `<id>` 加到 `packages/packages.json`；
4. 重启 `launch.cmd`。

---

## 安全

前端只传 `package_id`，不能传任意 `weights` 路径。  
包必须在 `packages.json` 中注册。

---

## 相关文档

- `docs/模型包.html`
- `docs/训练超参数.html`
- `docs/模型架构.html`
