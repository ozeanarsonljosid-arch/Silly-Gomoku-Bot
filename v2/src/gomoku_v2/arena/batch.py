"""批量对局：跑 N 局 → 落盘 → 打表。

一条命令走完 M1 的三件事，省得手动跑两个脚本。
"""

import time
from collections import Counter

from gomoku_v2.arena.play import run
from gomoku_v2.arena.stats import format_table, summarize, win_rate
from gomoku_v2.arena.store import new_run_dir, save
from gomoku_v2.bots.random_player import RandomPlayer


def play_many(games: int, move_limit: float = 30.0):
    """跑 N 局随机对局，返回 (records, errors)。"""
    records, errors = [], []
    for index in range(games):
        black = RandomPlayer(seed=index * 2)
        white = RandomPlayer(seed=index * 2 + 1)
        try:
            records.append(run(black, white, move_limit=move_limit))
        except Exception as exc:                  # noqa: BLE001 - 批量跑就是不希望一局炸全批
            errors.append((index, repr(exc)))
    return records, errors


def main(games: int = 100, runs_dir=None) -> int:
    started = time.perf_counter()
    records, errors = play_many(games)
    elapsed = time.perf_counter() - started

    if not records:
        print("一局都没跑成")
        return 1

    run_dir = new_run_dir(runs_dir) if runs_dir else new_run_dir()
    target = save(records, run_dir)
    stats = summarize([record.__dict__ for record in records])

    print(f"跑了 {games} 局，成功 {len(records)} 局，异常 {len(errors)} 局"
          f"（耗时 {elapsed:.2f} 秒）")
    print(format_table(stats, f"运行 {run_dir.name}"))
    print(f"黑胜率 {win_rate(stats, 'black'):.1%}　白胜率 {win_rate(stats, 'white'):.1%}")
    print(f"棋谱写入 {target}")

    for index, message in errors[:5]:
        print(f"  第 {index} 局异常: {message}")
    return 0 if not errors else 1
