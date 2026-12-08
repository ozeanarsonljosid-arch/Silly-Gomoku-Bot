"""把一批棋谱（字典列表）汇总成统计数字。

纯函数：输入 load() 读出来的行，输出一个字典，便于测试与复用。
"""

from collections import Counter


def summarize(rows) -> dict:
    """返回局数、胜负分布、超时数、平均手数、每步耗时（毫秒）。"""
    games = len(rows)
    results = Counter(row["result"] for row in rows)

    moves = [seconds for row in rows for seconds in row.get("move_seconds", [])]
    plies = sum(row["plies"] for row in rows)
    timeouts = sum(1 for row in rows if row.get("timed_out"))

    def per_move(scale: float) -> float:
        return sum(moves) / len(moves) * scale if moves else 0.0

    return {
        "games": games,
        "black_win": results["black_win"],
        "white_win": results["white_win"],
        "draw": results["draw"],
        "max_plies": results["max_plies"],
        "timeouts": timeouts,
        "avg_plies": plies / games if games else 0.0,
        "avg_move_ms": per_move(1000),
        "min_move_ms": min(moves) * 1000 if moves else 0.0,
        "max_move_ms": max(moves) * 1000 if moves else 0.0,
    }


def win_rate(stats: dict, side: str) -> float:
    """某一方的胜率：分母是总局数（和棋、超时都算在内）。"""
    if not stats["games"]:
        return 0.0
    key = "black_win" if side == "black" else "white_win"
    return stats[key] / stats["games"]
