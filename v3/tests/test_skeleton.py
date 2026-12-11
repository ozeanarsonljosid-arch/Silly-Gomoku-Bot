"""骨架自检：包能导入、模块数量对得上。"""

import gomoku3
from gomoku3 import board, features, model, play, players, search, train


def test_package_imports():
    assert gomoku3.__name__ == "gomoku3"
    assert all(module is not None for module in (board, features, model, play, players, search, train))
