"""批量入口：一条命令跑 N 局、落盘、打表。

用法：
    uv run python scripts/batch.py 100
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_v2.arena.batch import main

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    raise SystemExit(main(count))
