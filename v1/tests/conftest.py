"""测试专用：把"电脑思考预算"调小，否则每个接口测试都要等十来秒。"""

import pytest

from gomoku_dp import server


@pytest.fixture(autouse=True)
def fast_ai(monkeypatch):
    monkeypatch.setattr(server, "AI_TIME_MS", 200)
    monkeypatch.setattr(server, "AI_MAX_DEPTH", 3)
