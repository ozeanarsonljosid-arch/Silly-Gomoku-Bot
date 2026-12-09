"""RL 沙盘的路由：把"请求长什么样"收在 rl 包内部。

约定：handle 不认识这个请求就返回 None，让调用方继续找别的路由。
这样 server 不需要知道 RL 有哪些操作。
"""

from gomoku_v2.rl.service import (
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
        if parts == ["rl", "state"]:
            return 200, snapshot(context)
        return None

    if parts == ["rl", "step"]:
        return 200, step(context)
    if parts == ["rl", "train"]:
        return 200, train_many(context, int(body.get("games", 100)))
    if parts == ["rl", "reset"]:
        return 200, reset(context, body.get("epsilon"))
    if parts == ["rl", "epsilon"]:
        return 200, set_epsilon(context, body.get("epsilon", 0.2))
    return None
