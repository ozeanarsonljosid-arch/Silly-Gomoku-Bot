# v2 架构（草案 v0.1）

> **状态：讨论稿。** 标注「待定」的地方还没做决定，先不要按它写代码。

---

## 一、依赖方向

```
        core          棋盘、规则、判定
         ↑
        bots          随机 / 搜索 / 学习型
         ↑
        arena         对局编排、统计、落盘
```

**规矩：箭头只能向上。`core` 不知道 `bots` 存在，`bots` 不知道 `arena` 存在。**

v1 违反的正是这条：`server.py`、`match.py`、`sanity.py` 三处各自 `new Searcher(...)`。

---

## 二、三个模块各管什么

| 模块 | 负责 | 不负责 |
|---|---|---|
| `core` | 棋盘状态、落子/撤销、胜负判定 | 该走哪、怎么评分 |
| `bots` | 输入一个局面，输出一个落点 | 谁跟谁下、记不记分 |
| `arena` | 让两个 bot 下完一局、记录、统计 | 任何棋类逻辑 |

---

## 三、Bot 接口（待定）

```python
class Bot:
    def choose(self, position) -> tuple[int, int]: ...
```

**三个待定问题：**

| # | 问题 | 选项 | 倾向 |
|---|---|---|---|
| 1 | `position` 传什么 | A 可变 `Game` ／ B 不可变快照 ／ C 两者都给 | **B**（可并行、不会改坏棋局） |
| 2 | 要不要 `reset()` | 无状态 bot 不需要；带缓存的 bot 需要 | 待定 |
| 3 | 要不要 `name` | arena 写棋谱要标记"这一手是谁下的" | 要 |

**B 的代价**：搜索型 bot 要自己复制棋盘（15×15 约 5 微秒，相对搜索可忽略）。

---

## 四、一局棋怎么走

```
arena.run(bot_black, bot_white, opening)
    position = core.new_game(opening)
    while 没结束:
        bot = bot_black if position.turn == BLACK else bot_white
        move = bot.choose(position)          # 只读
        position = core.play(position, move) # 返回新局面
    return 记录
```

**注意 `core.play` 返回新局面**（或提供 `play/undo` 让 arena 复用）——这一条取决于第三节的待定 1。

---

## 五、记录格式

```json
{"game": 17, "black": "v1-search-d4", "white": "random",
 "moves": [[7,7],[7,8]], "result": "black_win", "plies": 43}
```

**先定格式，再写实现。** 数据格式错了，后面要全部重跑。

---

## 六、不做什么（第一版）

| 不做 | 原因 |
|---|---|
| 神经网络 | M2 之前不碰 |
| MCTS | 先把 arena 跑通 |
| 多进程并行 | 先用单进程跑通 100 局 |
| Web 界面 | v1 已经有，v2 先不重复造 |

---

## 七、待定清单（下次讨论）

1. `position` 传可变还是不可变（A/B/C）
2. `core` 的落子接口：返回新对象，还是原地 `play/undo`（影响性能和并行）
3. 棋谱是否记录每步的搜索统计（节点数、深度、分数）——利于调试，文件变大
