"""model.py 的测试：输出形状、参数量、保存/加载。"""

import shutil
import uuid
from pathlib import Path

import torch

from ozean_v4.net.model import OzeanNet, OzeanNetLarge, count_parameters, load_model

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

def test_large_model_parameter_count_and_forward():
    model = OzeanNetLarge()
    assert count_parameters(model) == 603650

    x = torch.zeros(2, 3, 15, 15)
    logits, value = model(x)

    assert logits.shape == (2, 225)
    assert value.shape == (2,)
    assert torch.all(value >= -1) and torch.all(value <= 1)


def test_load_model_selects_small_or_large():
    import shutil
    import uuid
    from pathlib import Path as _Path

    root = _Path(__file__).resolve().parents[1] / "runs" / "_test"
    run_dir = root / uuid.uuid4().hex
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        small_path = run_dir / "small.pt"
        large_path = run_dir / "large.pt"
        OzeanNet().save(small_path)
        OzeanNetLarge().save(large_path)

        small = load_model(small_path)
        large = load_model(large_path)

        assert type(small) is OzeanNet
        assert type(large) is OzeanNetLarge
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            root.rmdir()
        except OSError:
            pass

