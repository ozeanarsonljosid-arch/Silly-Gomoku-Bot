"""registry.py —— 模型 / 玩家登记处。

唯一职责：id -> "怎么造一个 Player"。
API 的 GET /v1/models 读的就是这里。
"""

# TODO: ENTRIES = {
#   "linear-v3-default": {"kind": "linear", ...},
#   "random":            {"kind": "random", ...},
#   "human":             {"kind": "human", ...},
# }
# TODO: build_player(id, strategy) -> Player
# TODO: list_models() -> list[dict]
