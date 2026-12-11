# 三分钟读懂 v2 架构

> 这一页不讲代码，只讲**三件事**：谁负责什么、一局棋怎么走、为什么这么分。
> 想看图：[architecture.html](architecture.html)（分层） · [class-diagram.html](class-diagram.html)（类）
> 想看接口：[modules.html](modules.html)（每个模块吃什么、吐什么）
> 想知道"为什么这么定"：[decisions.md](decisions.md)

---

## 一、整个 v2 只有三个角色

| 角色 | 像什么 | 只做一件事 |
|---|---|---|
| **core** | 规则书 + 棋盘 | 这步能不能下？下完谁赢了？ |
| **bots** | 下棋的人 | 看一眼局面，说："我下这里" |
| **arena** | 裁判 + 记分员 | 让两个人轮流下，最后记谁赢 |

**就这三个。其余全是为了让它们跑起来的零件。**

---

## 二、一局棋的完整对话

```
裁判：摆一盘空棋 → core.new_game()
      ↓
裁判：「黑棋，你下哪？」          → black.choose(局面)
黑棋：「(7,7)」
      ↓
裁判：把子放上去，问规则书       → core.play(局面, (7,7))
规则书：「没结束，轮到白棋」
      ↓
裁判：「白棋，你下哪？」          → white.choose(新局面)
      ↓
…… 一直到有一方连成五 ……
      ↓
裁判：记下这局（谁赢、几手、走了哪些步） → 写进 runs/
```

**翻译成代码，就这五行：**

```python
position = core.new_game()
while not core.is_over(position):
    player = black if position.turn == BLACK else white
    move = player.choose(position)
    position = core.play(position, move)
record = Record(...)          # 写进 runs/
```

**记住这五行，就记住了 v2 的全部。**

---

## 三、两个关键决定

### ① 局面是"照片"，不是"真棋盘"

```python
move = player.choose(position)   # position 不可变，bot 改不了
```

**为什么**：bot 在搜索时会"试走一步、再撤回"。
如果给的是真棋盘，**中途崩了棋盘就毁了**；给照片，它想怎么比划都行。

**代价**：每步多复制一次棋盘，约 5 微秒。一次搜索要 100 毫秒，所以是 0.005%。

### ② 规则书不知道"有人在下棋"

```python
# core 里绝对不许出现
from gomoku_v2.bots import ...
```

**为什么**：v1 就是在这里栽的——`server.py`、`match.py`、`sanity.py` 三处各自 `new Searcher(...)`，
**想换一种 bot，要改三个文件**。

**规则书只管规则**，它甚至不知道对面是人还是程序。

---

## 四、目录地图（每个一句话）

| 目录 | 一句话 | 你要懂到什么程度 |
|---|---|---|
| `src/gomoku_v2/core/` | 棋盘和规则 | 「落子怎么判赢」 |
| `src/gomoku_v2/bots/` | 各种下棋的人 | 「bot 就是输入局面、输出落点」 |
| `src/gomoku_v2/arena/` | 裁判，负责让两人下完并记录 | 「谁跟谁下、怎么记分」 |
| `tests/` | 自动检查清单 | 「改完跑一遍」 |
| `runs/` | 实验记录 | 「结果去哪找」 |
| `docs/` | 计划、图、决策 | 会查 |
| `skills/` | 和我协作的规矩 | 会查 |
| `available_material/` | 给别人看的东西 | 会找 |

---

## 五、M0 只写四个东西

| 写什么 | 大概多少行 | 验收 |
|---|---|---|
| `core`：落子 / 判赢 / 撤销 | ~120 行 | 能自己下一盘棋（随机双方） |
| `RandomPlayer` | ~10 行 | 随机挑一个空点 |
| `Arena.run` | ~40 行 | 两个人下一整局，返回 Record |
| `tests` | ~40 行 | 100 局随机对局全部正常结束 |

**`SearchPlayer`（包装 v1）和 `NetPlayer` 先留空壳。**

---

## 六、如果你只能记住三句话

> **1. 规则书不知道有人在下棋。**
> **2. bot 只做一件事：看局面，给落点。**
> **3. 裁判负责问人、摆子、记分，不判断棋。**

---

## 七、还有不懂的地方

| 问题 | 去哪看 |
|---|---|
| 分层图长什么样 | [architecture.html](architecture.html) |
| 模块之间怎么连（网络图） | [module-network.html](module-network.html) |
| 类之间的关系 | [class-diagram.html](class-diagram.html) |
| 为什么选 B 不选 A | [decisions.md](decisions.md) 的 P1 |
| 下一步做什么 | [Plan/README.md](Plan/README.md) |
| 训练模型怎么想、为什么没学成 | [model/training.md](model/training.md) |
| 模型公式（64 维双视角） | [model/formulas.pdf](model/formulas.pdf) |
