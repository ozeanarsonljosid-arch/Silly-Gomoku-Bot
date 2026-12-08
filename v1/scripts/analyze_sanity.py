"""分析 sanity.py 的输出，看异常集中在哪种局面。"""

import json
import sys
from collections import Counter


def load(path):
    return json.load(open(path, encoding="utf-8"))


def main(path):
    data = load(path)
    results = data["results"]
    counts = data["counts"]

    total_plies = sum(r["plies"] for r in results)
    print(f"对局数: {len(results)}　总手数: {total_plies}　平均: {total_plies/len(results):.1f} 手/局")
    print("\n异常总计:")
    for kind, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {kind:<20} {n}")

    issues = []
    for r in results:
        for issue in r["issues"]:
            issues.append({**issue, "seed": r["seed"], "plies": r["plies"]})

    if not issues:
        print("\n没有异常。")
        return

    by_color = Counter(i.get("color") for i in issues if i.get("color"))
    print("\n按执子:")
    for color, n in by_color.items():
        print(f"  {color}: {n}")

    by_phase = Counter("开局(<=20)" if i["ply"] <= 20 else ("中局(21-60)" if i["ply"] <= 60 else "残局(>60)") for i in issues)
    print("\n按阶段:")
    for phase, n in by_phase.items():
        print(f"  {phase}: {n}")

    multi = Counter(i.get("count", 0) for i in issues if i["type"] == "allowed_open_four")
    print("\n允许对方做出活四的路数分布:", dict(sorted(multi.items())))

    print("\n前 5 个例子:")
    for i in issues[:5]:
        print("  ", i)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "available_material/experiments/sanity_depth2.json")
