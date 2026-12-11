"""players/agent.py —— 模型 + 打法 = 玩家。

唯一职责：把 Model 和 engine（护栏/搜索/抽样）组合起来。
这是唯一同时认识 Model 和 engine 的文件。
"""

# TODO: class Agent:
#   __init__(model, strategy="greedy"|"sample"|"search", **params)
#   choose(position) -> move
