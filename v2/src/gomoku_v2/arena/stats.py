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

def format_table(stats: dict, title: str = "") -> str:
    """把统计字典排成给人看的几行文本（脚本和批量入口共用）。"""
    lines = []
    if title:
        lines.append(f"{title}（{stats['games']} 局）")
    else:
        lines.append(f"{stats['games']} 局")
    lines.append(f"  黑胜     {stats['black_win']:>4}  ({win_rate(stats, 'black'):.1%})")
    lines.append(f"  白胜     {stats['white_win']:>4}  ({win_rate(stats, 'white'):.1%})")
    lines.append(f"  和棋     {stats['draw']:>4}")
    lines.append(f"  满手数   {stats['max_plies']:>4}")
    lines.append(f"  超时     {stats['timeouts']:>4}")
    lines.append(f"  平均手数 {stats['avg_plies']:>7.1f}")
    lines.append(
        f"  平均每步 {stats['avg_move_ms']:>7.3f} 毫秒"
        f"　最快 {stats['min_move_ms']:.3f} / 最慢 {stats['max_move_ms']:.3f}"
    )
    return "\n".join(lines)
