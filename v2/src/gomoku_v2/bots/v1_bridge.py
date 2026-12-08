"""把 v2 的 Position 转成 v1 的 Game。

v1 是冻结的，不安装、不改动；这里只在运行时把 v1/src 加进搜索路径。
"""

import sys
from pathlib import Path

V1_SRC = Path(__file__).resolve().parents[4] / "v1" / "src"
if str(V1_SRC) not in sys.path:
    sys.path.insert(0, str(V1_SRC))

from gomoku_dp.game import Game          # noqa: E402  （路径先加好再 import）
from gomoku_dp.search import Searcher    # noqa: E402

from gomoku_v2.core.position import BLACK, EMPTY, SIZE, WHITE, Position
from gomoku_v2.core.result import is_over, winner


def status_of(position: Position) -> str:
    """把 v2 的胜负翻译成 v1 用的字符串。"""
    champion = winner(position)
    if champion == BLACK:
        return "black_win"
    if champion == WHITE:
        return "white_win"
    if is_over(position):
        return "draw"
    return "playing"


def to_v1(position: Position) -> Game:
    """造一个和 position 完全一致的 v1 棋盘。"""
    game = Game()
    for row in range(SIZE):
        for col in range(SIZE):
            value = position.board[row][col]
            if value != EMPTY:
                game.board[row][col] = value

    game.turn = position.turn
    game.status = status_of(position)
    game.rebuild_hash()          # 直接改过 board，哈希要重算
    return game
