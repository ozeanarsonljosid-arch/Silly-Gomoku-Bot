"""架构测试：rl 包必须保持独立。

规则（见 docs/decisions.md）：
    core ← bots ← arena
    rl 自成一体：只依赖 rl 自己 + 标准库
    server 可以两边都依赖，反向禁止

这条测试用源码扫描兜底：如果哪天有人在 rl/ 里 import 了 core/bots/arena，
它会立刻失败，而不是等到出现循环依赖才发现。
"""

from pathlib import Path

RL_DIR = Path(__file__).resolve().parents[1] / "src" / "gomoku_v2" / "rl"
FORBIDDEN = ("gomoku_v2.core", "gomoku_v2.bots", "gomoku_v2.arena", "gomoku_v2.server")


def rl_sources():
    return sorted(RL_DIR.glob("*.py"))


def test_rl_package_has_files():
    assert rl_sources(), "rl 目录是空的？"


def test_rl_does_not_import_core_bots_or_arena():
    problems = []
    for path in rl_sources():
        text = path.read_text(encoding="utf-8")
        for name in FORBIDDEN:
            if name in text:
                problems.append(f"{path.name} 里出现了 {name}")

    assert not problems, "rl 包越界了：" + "；".join(problems)
