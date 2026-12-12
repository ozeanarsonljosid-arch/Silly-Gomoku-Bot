"""六组对阵并行跑车轮战，最后汇总排名。

每个子进程负责一组对阵（A vs B，10 局交替黑白），
子进程内部仍然顺序下棋；六组之间并行。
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

PAIRS = [
    ("s800", "c100"),
    ("s800", "ref-large"),
    ("s800", "v3-teacher"),
    ("c100", "ref-large"),
    ("c100", "v3-teacher"),
    ("ref-large", "v3-teacher"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="六组并行车轮战")
    parser.add_argument("--games-per-pair", type=int, default=10)
    parser.add_argument("--simulations", type=int, default=600)
    args = parser.parse_args()

    registry = load_registry(ROOT)
    out_dir = ROOT / "runs" / "round_robin_parallel"
    out_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"

    processes = []
    started = time.perf_counter()
    for index, (a, b) in enumerate(PAIRS):
        out_path = out_dir / f"{index:02d}-{a}-vs-{b}.json"
        command = [
            sys.executable,
            str(ROOT / "scripts" / "eval_model_match.py"),
            "--a", str(registry[a].weights),
            "--b", str(registry[b].weights),
            "--games", str(args.games_per_pair),
            "--simulations", str(args.simulations),
            "--out", str(out_path),
        ]
        if registry[a].use_vcf:
            command.append("--a-vcf")
        if registry[b].use_vcf:
            command.append("--b-vcf")
        processes.append((a, b, out_path, subprocess.Popen(
            command,
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )))

    table = {pid: {"wins": 0, "losses": 0, "draws": 0} for pid in registry}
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
        "pairs": PAIRS,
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
