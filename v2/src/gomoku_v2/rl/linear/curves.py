"""训练曲线：误差图与 ε 图各一张（decisions D21）。

为什么用 pgfplots 而不是 matplotlib：
    项目本来就依赖 TeX（论文、公式表），TeX 是既有工具；
    而 matplotlib 不在项目的 uv 环境里，装它会给别人增加一道门槛。
    所以这里生成 .tex，用 xelatex 编译，再用 pdftoppm 转 PNG。

用法：
    python -m gomoku_v2.rl.linear.curves --games 1200 --opponent frozen
    （会在 reports/ 下生成 curve_error.png / curve_eps.png / curve.json）
"""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from gomoku_v2.rl.linear.model import LinearModel
from gomoku_v2.rl.linear.train import train

DEFAULT_OUT = Path(__file__).resolve().parent / "reports"

_TEMPLATE = r"""\documentclass[11pt]{article}
\usepackage[paperwidth=18cm,paperheight=9cm,margin=0.6cm]{geometry}
\usepackage{amsmath}
\usepackage{ctex}
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}
\pagestyle{empty}
\begin{document}
\begin{center}
{\large\bfseries %(title)s}
\end{center}
\begin{tikzpicture}
\begin{axis}[
    width=16cm, height=6.5cm,
    ymin=0,
    xlabel={训练局数},
    ylabel={%(ylabel)s},
    grid=major,
    legend pos=%(legend)s,
]
\addplot[thick, mark=*, color=%(color)s] coordinates {
%(points)s
};
\end{axis}
\end{tikzpicture}
\end{document}
"""


def write_curve_json(history, path: Path) -> Path:
    """把训练历史写成 JSON（原始点，方便别人重画）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _points(history, key):
    return "".join(f"    ({point['episode']}, {point[key]:.6f})\n" for point in history)


def render_curve(history, out_dir: Path, key: str, filename: str,
                 title: str, ylabel: str, color: str, legend: str) -> Path:
    """生成一张图：.tex -> .pdf -> .png。返回 png 路径。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_path = out_dir / f"{filename}.tex"
    tex_path.write_text(
        _TEMPLATE % {
            "title": title,
            "ylabel": ylabel,
            "color": color,
            "legend": legend,
            "points": _points(history, key),
        },
        encoding="utf-8",
    )

    xelatex = shutil.which("xelatex")
    pdftoppm = shutil.which("pdftoppm")
    if not xelatex or not pdftoppm:
        raise RuntimeError("需要 xelatex 与 pdftoppm 才能生成图片")

    result = subprocess.run(
        [xelatex, "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
        cwd=out_dir, capture_output=True,
    )
    if result.returncode != 0:
        log_path = out_dir / f"{filename}.log"
        tail = ""
        if log_path.exists():
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            tail = "\n".join(lines[-15:])
        raise RuntimeError(
            f"xelatex 编译失败（退出码 {result.returncode}）。\n"
            f"日志尾部：\n{tail}\n"
            f"可用 --render-only 或手动运行 xelatex 排查。"
        )
    pdf_path = out_dir / f"{filename}.pdf"
    subprocess.run(
        [pdftoppm, "-png", "-r", "150", "-singlefile", pdf_path.name, filename],
        cwd=out_dir, check=True, capture_output=True,
    )
    for suffix in (".aux", ".log"):
        leftover = out_dir / f"{filename}{suffix}"
        if leftover.exists():
            leftover.unlink()
    return out_dir / f"{filename}.png"


def render_both(history, out_dir: Path = DEFAULT_OUT) -> dict:
    """误差图 + ε 图，返回两张 png 的路径。"""
    error_png = render_curve(
        history, out_dir, key="mean_abs_error",
        filename="curve_error", title="训练误差曲线",
        ylabel="平均绝对误差", color="blue!70!black", legend="north east",
    )
    eps_png = render_curve(
        history, out_dir, key="epsilon",
        filename="curve_eps", title="探索率退火曲线",
        ylabel="探索率 ε", color="orange!80!black", legend="north east",
    )
    return {"error": error_png, "epsilon": eps_png}


def main() -> int:
    parser = argparse.ArgumentParser(description="训练并画两张曲线")
    parser.add_argument("--games", type=int, default=1200)
    parser.add_argument("--opponent", default="frozen")
    parser.add_argument("--record-every", type=int, default=100)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--render-only", action="store_true",
                        help="不训练，直接按现有 curve.json 重画")
    args = parser.parse_args()

    out_dir = Path(args.out)
    if args.render_only:
        history = json.loads((out_dir / "curve.json").read_text(encoding="utf-8"))
        paths = render_both(history, out_dir)
        print(f"仅重画：{len(history)} 个点")
        for name, path in paths.items():
            print(f"  {name}: {path}")
        return 0

    model = LinearModel()
    result = train(model, __import__("random").Random(42), games=args.games,
                   record_every=args.record_every, opponent=args.opponent)

    write_curve_json(result["history"], out_dir / "curve.json")
    paths = render_both(result["history"], out_dir)

    print(f"训练 {args.games} 局（对手 {args.opponent}），胜负 {result['wins']}")
    for name, path in paths.items():
        print(f"  {name}: {path}")
    print(f"  原始点: {out_dir / 'curve.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
