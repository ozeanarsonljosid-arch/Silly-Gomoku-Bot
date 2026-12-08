"""测试：健康检查该回什么，不存在的路径该回什么。

注意：这里既没启动服务器，也没联网。
测的是 route() 这个纯函数——这是"把能测的部分单独拿出来"的第一个例子。
"""

from gomoku_dp.server import route


def test_health_returns_ok():
    status, body = route("/health")
    assert status == 200
    assert body["ok"] is True
    assert body["service"] == "gomoku-dp"


def test_unknown_path_returns_404():
    status, body = route("/nope")
    assert status == 404
    assert body["ok"] is False
    assert body["error"] == "not_found"
    assert body["path"] == "/nope"
