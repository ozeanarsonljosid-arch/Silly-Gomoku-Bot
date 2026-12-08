"""冒烟测试：只验证包能被导入、pytest 的 pythonpath 配置有效。

真正的测试（对局能跑完、搜索 bot 赢随机 bot）等 M0 有实现之后再加。
"""


def test_package_imports():
    import gomoku_v2

    assert gomoku_v2.__doc__


def test_submodules_import():
    from gomoku_v2 import arena, bots, core

    assert core is not None
    assert bots is not None
    assert arena is not None
