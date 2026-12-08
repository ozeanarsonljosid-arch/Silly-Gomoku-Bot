"""冒烟测试：跑 N 局随机对局，看有没有异常、看基本统计。

用法：
    python scripts/smoke.py            # 默认 100 局
    python scripts/smoke.py 500        # 跑 500 局
"""

import sys
import time
from collections import Counter
from pathlib import Path

# 直接运行脚本时，把 src 加进搜索路径（等价于 pytest 里的 pythonpath 设置）
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.play import run
from gomoku_v2.arena.store import new_run_dir, save
from gomoku_v2.bots.random_player import RandomPlayer


def main(games: int = 100) -> int:
    results = Counter()
    records = []
    plies = 0
    errors = []
    started = time.perf_counter()

    for i in range(games):
        black = RandomPlayer(seed=i * 2)
        white = RandomPlayer(seed=i * 2 + 1)
        try:
            record = run(black, white)
        except Exception as exc:                 # noqa: BLE001 - 冒烟就是要抓所有异常
            errors.append((i, repr(exc)))
            continue
        results[record.result] += 1
        plies += record.plies
        records.append(record)

    seconds = time.perf_counter() - started
    total = sum(results.values())

    print(f"跑了 {games} 局，正常结束 {total} 局，异常 {len(errors)} 局")
    print(f"用时 {seconds:.2f} 秒（平均 {seconds / max(games, 1) * 1000:.1f} 毫秒/局）")
    if total:
        print(f"平均手数 {plies / total:.1f}")
    for key in ("black_win", "white_win", "draw", "max_plies"):
        if results[key]:
            print(f"  {key:<10} {results[key]:>4} 局")
    for index, message in errors[:5]:
        print(f"  第 {index} 局异常: {message}")

    if records:
        run_dir = new_run_dir()
        target = save(records, run_dir)
        print(f"棋谱已写入 {target}（{len(records)} 行）")

    return 0 if not errors else 1


if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    raise SystemExit(main(count))
