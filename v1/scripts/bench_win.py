"""对比两种胜负判定的耗时。

用法：python scripts/bench_win.py

两种实现：
  _has_five()      整盘扫描，4500 次比较级别（笨，但对）
  _has_five_at()   只看落点周围，约 32 次比较（快，但要靠对拍证明等价）
"""

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_dp.game import BLACK, WHITE, Game  # noqa: E402


def random_games(count: int, plies: int, seed: int) -> list[Game]:
    """造一批下到一半的棋局，作为计时用的样本。"""
    rng = random.Random(seed)
    games = []
    for _ in range(count):
        game = Game()
        for _ in range(plies):
            if game.status != "playing":
                break
            game.play(*rng.choice(game.legal_moves()))
        if game.status == "playing":
            games.append(game)
    return games


def bench(game: Game) -> tuple[float, float]:
    row, col, player = game.history[-1][:3]
    loops = 200

    start = time.perf_counter()
    for _ in range(loops):
        game._has_five(player)
    naive = (time.perf_counter() - start) / loops

    start = time.perf_counter()
    for _ in range(loops):
        game._has_five_at(row, col, player)
    fast = (time.perf_counter() - start) / loops

    return naive, fast


def main() -> None:
    games = random_games(count=20, plies=40, seed=7)
    if not games:
        print("没造出样本，换个种子")
        return

    totals = []
    for game in games:
        totals.append(bench(game))

    naive_us = sum(n for n, _ in totals) / len(totals) * 1e6
    fast_us = sum(f for _, f in totals) / len(totals) * 1e6

    print(f"样本：{len(games)} 局，每局 40 手")
    print(f"整盘扫描  : {naive_us:8.1f} 微秒/次")
    print(f"只看落点  : {fast_us:8.1f} 微秒/次")
    print(f"倍数      : {naive_us / fast_us:8.1f} 倍")


if __name__ == "__main__":
    main()
