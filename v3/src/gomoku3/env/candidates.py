"""env/candidates.py —— 候选点。

唯一职责：从局面生成可落子的点。
空盘中心 3×3；否则距任一棋子 <= 3 格。
"""

# TODO: candidates(board, radius=3) -> list[(row, col)]
