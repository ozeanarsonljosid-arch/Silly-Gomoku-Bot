"""六选手车轮战：四个参数包 + v1 + v3。

15 组对阵并行；每组 10 局，交替黑白。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ozean_v4.model_packages import load_registry  # noqa: E402

IDS = ["s800", "c100", "ref-large", "v3-teacher", "v1", "v3"]


def main() -> int:
    parser = argparse.ArgumentParser(description="六选手车轮战")
    parser.add_argument("--games-per-pair", type=int, default=10)
    parser.add_argument("--opening-plies", type=int, default=0)
    args = parser.parse_args()

    registry = load_registry(ROOT)
    out_dir = ROOT / "runs" / "round_robin_six"
    out_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"

    pairs = []
    for i, a in enumerate(IDS):
        for b in IDS[i + 1:]:
            pairs.append((a, b))

    processes = []
    started = time.perf_counter()
    for index, (a, b) in enumerate(pairs):
        out_path = out_dir / f"{index:02d}-{a}-vs-{b}.json"
        command = [
            sys.executable,
            str(ROOT / "scripts" / "eval_any_match.py"),
            "--a", a,
            "--b", b,
            "--games", str(args.games_per_pair),
            "--opening-plies", str(args.opening_plies),
            "--out", str(out_path),
        ]
        processes.append((a, b, out_path, subprocess.Popen(
            command,
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )))

    table = {pid: {"wins": 0, "losses": 0, "draws": 0} for pid in IDS}
    matches = []
    for a, b, out_path, process in processes:
        _, stderr = process.communicate()
        if process.returncode != 0:
            detail = stderr.decode("utf-8", errors="replace")[-2000:]
            raise SystemExit(f"{a} vs {b} 失败: {detail}")
        payload = json.loads(out_path.read_text(encoding="utf-8"))
        table[a]["wins"] += payload["a_wins"]
        table[a]["losses"] += payload["b_wins"]
        table[a]["draws"] += payload["draws"]
        table[b]["wins"] += payload["b_wins"]
        table[b]["losses"] += payload["a_wins"]
        table[b]["draws"] += payload["draws"]
        matches.append(payload)
        print(f"{a} vs {b}: {payload['a_wins']}-{payload['b_wins']} (和 {payload['draws']})", flush=True)

    standings = sorted(
        table.items(),
        key=lambda item: (item[1]["wins"], -item[1]["losses"]),
        reverse=True,
    )
    result = {
        "seconds": round(time.perf_counter() - started, 1),
        "pairs": pairs,
        "table": table,
        "standings": [{"id": pid, **record} for pid, record in standings],
        "matches": matches,
    }
    path = out_dir / "standings.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
