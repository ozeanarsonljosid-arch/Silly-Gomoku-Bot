# linear · 部分六（占位）

计划中的内容：

- `features.py`：复用 v1 的 572 窗口计数（或将来的叶子模块 `gomoku_v2/features.py`）
- `model.py`：`Q(s,a) = w · f(s,a)`，用权重算分选点
- `train.py`：自博弈产数据 + 权重更新（冻结对手）
- `server.py`：端口 **8200**，自己的沙盘页
- 产物：`runs/linear/weights.json`（含格式版本号），由 `bots/LinearPlayer` 读取

**边界**：本子包不 import `core`/`bots`/`arena`；与产品通过**文件格式**对接。