# network · 部分七（占位）

计划中的内容：

- `net.py`：小卷积 + 双头（策略 225 / 价值 1）
- `mcts.py`：搜索产生策略目标
- `train.py`：自博弈 + 训练循环
- `server.py`：端口 **8300**
- 产物：`runs/network/net.pt`，由 `bots/NetPlayer` 读取

**前提**：算力到位（学校机器），先缩到 9×9。

**边界**：同部分六——只通过文件对接，不 import 产品代码。