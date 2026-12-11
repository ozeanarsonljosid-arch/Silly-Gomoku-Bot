"""打印一局人机对局记录（runs/human_games/<日期>/<game_id>.jsonl）。

用法：
    uv run python scripts/show_human_game.py <文件路径>
"""

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: show_human_game.py <jsonl 文件>")
        return 1
    path = Path(sys.argv[1])
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    if not lines:
        print("空文件")
        return 1

    print(f"局 id: {lines[0]['game_id']}  模型: {lines[0]['model']}  步数: {len(lines)}")
    for index, record in enumerate(lines, 1):
        print(f"{index:>2}. 你 {record['human']}  电脑 {record['bot']}  "
              f"状态 {record['status']}")
    final = lines[-1]
    print()
    print("最终棋盘（X=你，O=电脑）：")
    for row in final["board"]:
        print(" ".join({0: ".", 1: "X", 2: "O"}[cell] for cell in row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
