"""下载 KataGo-Gomoku 蒸馏数据的一个子集。

示例：
    cd v4
    uv run python scripts/download_katago.py --shards 10 --val-shards 2

默认只下 fs15x（无禁手 15×15），和 v4 的规则一致。
数据落在 v4/dataset/fs15x_label28b/{train,val}/data*.npz。
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://modelscope.cn/datasets/sigmoid/katago-gomoku-distill-2025.5/resolve/master/"
PREFIX = "fs15x_label28b"


def download(url: str, target: Path) -> None:
    """用 urllib 下载；支持跨域重定向到 ModelScope 的 LFS CDN。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and target.stat().st_size > 0:
        print(f"skip  {target}")
        return

    print(f"GET   {url}")
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    target.write_bytes(data)
    print(f"  ->  {target}  {len(data)} bytes")


def main() -> int:
    parser = argparse.ArgumentParser(description="下载 KataGo-Gomoku fs15x 子集")
    parser.add_argument("--shards", type=int, default=10, help="train 下载多少个 npz")
    parser.add_argument("--val-shards", type=int, default=2, help="val 下载多少个 npz")
    parser.add_argument("--out", default=str(ROOT / "dataset"), help="数据根目录")
    args = parser.parse_args()

    out = Path(args.out)
    for split, count in (("train", args.shards), ("val", args.val_shards)):
        for index in range(count):
            download(
                f"{BASE}{PREFIX}/{split}/data{index}.npz",
                out / PREFIX / split / f"data{index}.npz",
            )

    # 每个 shard 有一个很小的 json，记录行数；顺手下下来。
    for split, count in (("train", args.shards), ("val", args.val_shards)):
        for index in range(count):
            download(
                f"{BASE}{PREFIX}/{split}/data{index}.json",
                out / PREFIX / split / f"data{index}.json",
            )

    (out / "download_meta.json").write_text(
        json.dumps(
            {
                "source": "https://modelscope.cn/datasets/sigmoid/katago-gomoku-distill-2025.5",
                "license": "Apache-2.0",
                "rule": "fs15x",
                "train_shards": args.shards,
                "val_shards": args.val_shards,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
