"""架构测试：模块边界必须靠测试守住。

规则（见 docs/decisions.md D12 / D16）：
    core ← bots ← arena          产品内部方向
    rl/{tabular,linear,network}  三个部分互不 import
    rl 可以 import 产品（core/bots/arena），但产品不许 import rl
    features.py 是叶子模块（无 import），两边共用
"""

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "gomoku_v2"
RL_DIR = SRC / "rl"
PARTS = ("tabular", "linear", "network")
PRODUCT_MODULES = ("core", "bots", "arena", "server.py")
IMPORT_LINE = re.compile(r"^\s*(from|import)\s+\S+", re.MULTILINE)


def product_sources():
    found = []
    for name in PRODUCT_MODULES:
        path = SRC / name
        if path.is_dir():
            found.extend(sorted(path.glob("*.py")))
        elif path.suffix == ".py":
            found.append(path)
    return found


def part_sources(part: str):
    return sorted(p for p in (RL_DIR / part).rglob("*.py") if "__pycache__" not in str(p))


def test_each_part_has_its_own_folder_and_launcher():
    for part in PARTS:
        folder = RL_DIR / part
        assert folder.is_dir(), f"缺少子包 {part}/"
        assert (folder / "launch.cmd").is_file(), f"{part}/ 里缺少 launch.cmd"


def test_product_does_not_import_rl():
    """产品不该知道实验的存在（D16 唯一保留的方向限制）。"""
    problems = []
    for path in product_sources():
        text = path.read_text(encoding="utf-8")
        if "gomoku_v2.rl" in text:
            problems.append(path.name)

    assert not problems, "正式产品里有实验代码：" + "、".join(problems)


def test_parts_do_not_import_each_other():
    """三个实验部分各管各的，不让一个部分拖累另一个。"""
    problems = []
    for part in PARTS:
        for path in part_sources(part):
            text = path.read_text(encoding="utf-8")
            for other in PARTS:
                if other == part:
                    continue
                if f"gomoku_v2.rl.{other}" in text:
                    problems.append(f"{part}/{path.name} 引用了 {other}")

    assert not problems, "实验各部分互相依赖了：" + "；".join(problems)


def test_features_is_a_leaf():
    """features.py 一旦存在，就不许 import 任何 gomoku_v2 模块（只看 import 行）。"""
    path = SRC / "features.py"
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    imports = "\n".join(IMPORT_LINE.findall(text))
    assert "gomoku_v2" not in imports, "features.py 必须是叶子模块，实际 import 了：" + imports