"""S16.1 的测试：查到/查不到、写入、导入导出、互不影响。"""

from gomoku_v2.rl.tabular.qtable import QTable


def test_new_table_is_empty_and_defaults_to_zero():
    q = QTable()

    assert len(q) == 0
    assert q.get("102100000|4") == 0.0


def test_set_then_get():
    q = QTable()
    q.set("102100000|4", 0.35)

    assert q.get("102100000|4") == 0.35
    assert len(q) == 1


def test_values_are_stored_as_float():
    q = QTable()
    q.set("k", 1)

    assert isinstance(q.get("k"), float)


def test_to_dict_returns_a_copy():
    q = QTable()
    q.set("k", 0.5)
    dump = q.to_dict()
    dump["k"] = 9.9
    dump["new"] = 1.0

    assert q.get("k") == 0.5        # 外部改拷贝，不影响原表
    assert len(q) == 1


def test_from_dict_round_trip_and_isolation():
    source = {"a|1": 0.1, "b|2": -0.4}
    q = QTable.from_dict(source)
    source["a|1"] = 9.9

    assert len(q) == 2
    assert q.get("a|1") == 0.1      # 原字典被改，表不受影响
    assert q.get("b|2") == -0.4
