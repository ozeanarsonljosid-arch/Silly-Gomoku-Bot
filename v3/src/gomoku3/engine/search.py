"""engine/search.py —— 搜索。

唯一职责：用任意 Model 的分数做 negamax + αβ + TT + 迭代加深。
不 import 具体模型（只接收 Model 协议）。
"""

# TODO: search(position, model, budget_ms, max_depth) -> move
# TODO: 置换表 / 走子排序 / 威胁延伸
