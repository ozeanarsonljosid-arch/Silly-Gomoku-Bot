"""让 v1 引擎和随机玩家对打，看胜率。

用法：
    uv run python scripts/match.py 20      # 先跑 20 局看速度
    uv run python scripts/match.py 100     # 正式验收

轮流交换黑白，避免"只测一边"。
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.play import run
from gomoku_v2.arena.stats import format_table, summarize
from gomoku_v2.arena.store import new_run_dir, save
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.bots.search_player import SearchPlayer


def one_game(index: int, time_limit_ms: int, depth: int):
    """偶数局 v1 执黑，奇数局 v1 执白。"""
    engine = SearchPlayer(time_limit_ms=time_limit_ms, depth=depth, max_depth=depth)
    other = RandomPlayer(seed=index)
    if index % 2 == 0:
        return run(engine, other)
    return run(other, engine)


def main(games: int = 20, time_limit_ms: int = 100, depth: int = 2) -> int:
    started = time.perf_counter()
    records = []
    for index in range(games):
        records.append(one_game(index, time_limit_ms, depth))
        print(f"  第 {index + 1}/{games} 局完成（{time.perf_counter() - started:.1f} 秒）")

    stats = summarize([record.__dict__ for record in records])
    wins = stats["black_win"] + stats["white_win"]      # v1 两边都算赢
    run_dir = new_run_dir()
    target = save(records, run_dir)

    print()
    print(format_table(stats, f"v1 vs 随机 · {run_dir.name}"))
    print(f"v1 胜 {wins} / {stats['games']} = {wins / stats['games']:.1%}")
    print(f"棋谱写入 {target}")
    return 0


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    raise SystemExit(main(count))
