"""P0 冒烟：包能导入，版本号存在，env 的公开名字可用。"""

import ozean_v4
from ozean_v4.env import BLACK, EMPTY, SIZE, empty_board, new_game


def test_package_has_version():
    assert ozean_v4.__version__ == "0.1.0"


def test_env_is_importable():
    assert SIZE == 15
    assert BLACK == 1
    assert EMPTY == 0
    assert len(empty_board()) == SIZE
    assert new_game().turn == BLACK
