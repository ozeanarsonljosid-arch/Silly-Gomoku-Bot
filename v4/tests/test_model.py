"""model.py 的测试：输出形状、参数量、保存/加载。"""

import shutil
import uuid
from pathlib import Path

import torch

from ozean_v4.net.model import OzeanNet, count_parameters

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


def test_forward_shapes():
    model = OzeanNet().eval()
    x = torch.zeros((2, 3, 15, 15), dtype=torch.float32)

    with torch.no_grad():
        logits, value = model(x)

    assert logits.shape == (2, 225)
    assert value.shape == (2,)
    assert torch.isfinite(logits).all()
    assert torch.isfinite(value).all()
    assert ((value >= -1) & (value <= 1)).all()


def test_parameter_count_is_60610():
    model = OzeanNet()
    expected = {
        "conv1": 896,
        "conv2": 18_496,
        "conv3": 36_928,
        "policy": 65,
        "value_fc1": 4_160,
        "value_fc2": 65,
    }

    for name, count in expected.items():
        actual = sum(p.numel() for p in getattr(model, name).parameters())
        assert actual == count, f"{name}: {actual} != {count}"

    assert count_parameters(model) == 60_610


def test_save_and_load_roundtrip():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    try:
        model = OzeanNet().eval()
        path = run_dir / "weights.pt"
        model.save(path)

        loaded = OzeanNet.load(path).eval()
        x = torch.zeros((1, 3, 15, 15), dtype=torch.float32)
        with torch.no_grad():
            logits, value = model(x)
            loaded_logits, loaded_value = loaded(x)

        assert torch.allclose(logits, loaded_logits)
        assert torch.allclose(value, loaded_value)
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass
