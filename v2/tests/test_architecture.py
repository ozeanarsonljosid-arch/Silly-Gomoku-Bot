"""架构测试：模块边界必须靠测试守住。

规则（见 docs/decisions.md D11/D12/D13）：
    core ← bots ← arena
    rl 自成一体：只依赖 rl 自己 + 标准库
    正式产品（core/bots/arena/server）不许 import rl
    rl 的每个部分（tabular/linear/network）自带 launch.cmd
"""

from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "gomoku_v2"
RL_DIR = SRC / "rl"
PARTS = ("tabular", "linear", "network")
FORBIDDEN_IN_RL = ("gomoku_v2.core", "gomoku_v2.bots", "gomoku_v2.arena", "gomoku_v2.server")
PRODUCT_MODULES = ("core", "bots", "arena", "server.py")


def rl_sources():
    return sorted(p for p in RL_DIR.rglob("*.py") if "__pycache__" not in str(p))


def product_sources():
    found = []
    for name in PRODUCT_MODULES:
        path = SRC / name
        if path.is_dir():
            found.extend(sorted(path.glob("*.py")))
        elif path.suffix == ".py":
            found.append(path)
    return found


def test_rl_package_has_files():
    assert rl_sources(), "rl 目录是空的？"


def test_each_part_has_its_own_folder_and_launcher():
    for part in PARTS:
        folder = RL_DIR / part
        assert folder.is_dir(), f"缺少子包 {part}/"
        assert (folder / "launch.cmd").is_file(), f"{part}/ 里缺少 launch.cmd"


def test_rl_does_not_import_the_product():
    problems = []
    for path in rl_sources():
        text = path.read_text(encoding="utf-8")
        for name in FORBIDDEN_IN_RL:
            if name in text:
                problems.append(f"{path.relative_to(RL_DIR)} 里出现了 {name}")

    assert not problems, "rl 包越界了：" + "；".join(problems)


def test_product_does_not_import_rl():
    """反过来也一样：正式产品不该知道实验的存在。"""
    problems = []
    for path in product_sources():
        text = path.read_text(encoding="utf-8")
        if "gomoku_v2.rl" in text:
            problems.append(path.name)

    assert not problems, "正式产品里有实验代码：" + "、".join(problems)