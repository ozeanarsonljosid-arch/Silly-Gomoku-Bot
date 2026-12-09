"""RL 沙盘的路由：把"请求长什么样"收在 rl 包内部。

沙盘有自己的小程序（port 8100），路径从简：
    GET  /state
    POST /step  /train  /reset  /epsilon
handle 不认识就返回 None。
"""

from gomoku_v2.rl.tabular.service import (
    reset,
    set_epsilon,
    snapshot,
    step,
    train_many,
)


def handle(method: str, parts: list, body: dict, context: dict):
    """返回 (状态码, 数据)，或 None 表示"这不是我的路由"。"""
    body = body or {}

    if method == "GET":
        if parts == ["state"]:
            return 200, snapshot(context)
        return None

    if parts == ["step"]:
        return 200, step(context)
    if parts == ["train"]:
        return 200, train_many(context, int(body.get("games", 100)))
    if parts == ["reset"]:
        return 200, reset(context, body.get("epsilon"))
    if parts == ["epsilon"]:
        return 200, set_epsilon(context, body.get("epsilon", 0.2))
    return None