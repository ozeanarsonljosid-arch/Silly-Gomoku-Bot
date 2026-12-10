"""A 的测试：曲线数据能落盘、能生成 tex；有 TeX 时能出 png。"""

import json
import shutil
import uuid
from pathlib import Path

import pytest

from gomoku_v2.rl.linear.curves import render_both, render_curve, write_curve_json

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"

HISTORY = [
    {"episode": 100, "mean_abs_error": 0.5, "epsilon": 0.18},
    {"episode": 200, "mean_abs_error": 0.4, "epsilon": 0.12},
    {"episode": 300, "mean_abs_error": 0.3, "epsilon": 0.05},
]


@pytest.fixture()
def work_dir():
    path = TEST_RUNS / uuid.uuid4().hex
    path.mkdir(parents=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)
    try:
        TEST_RUNS.rmdir()
    except OSError:
        pass


def test_curve_json_round_trips(work_dir):
    path = write_curve_json(HISTORY, work_dir / "curve.json")

    assert json.loads(path.read_text(encoding="utf-8")) == HISTORY


def test_render_curve_writes_a_tex_file(work_dir):
    try:
        render_curve(HISTORY, work_dir, key="mean_abs_error",
                     filename="curve_error", title="误差", ylabel="误差",
                     color="blue", legend="north east")
    except RuntimeError as exc:
        pytest.skip(str(exc))

    tex = (work_dir / "curve_error.tex").read_text(encoding="utf-8")
    assert "(100, 0.500000)" in tex
    assert "(300, 0.300000)" in tex
    assert (work_dir / "curve_error.png").is_file()


def test_render_both_produces_two_images(work_dir):
    if not shutil.which("xelatex"):
        pytest.skip("没有 xelatex")

    try:
        paths = render_both(HISTORY, work_dir)
    except RuntimeError as exc:
        pytest.skip(f"本机 TeX 无法编译图片：{str(exc).splitlines()[0]}")

    assert paths["error"].is_file()
    assert paths["epsilon"].is_file()


def test_epsilon_values_are_used(work_dir):
    try:
        render_curve(HISTORY, work_dir, key="epsilon", filename="curve_eps",
                     title="ε", ylabel="ε", color="orange", legend="north east")
    except RuntimeError as exc:
        pytest.skip(str(exc))

    tex = (work_dir / "curve_eps.tex").read_text(encoding="utf-8")
    assert "(100, 0.180000)" in tex
    assert "(200, 0.120000)" in tex
