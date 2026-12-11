"""settings.py 的测试：权重解析优先级。"""

from pathlib import Path

from ozean_v4 import settings


def test_environment_variable_has_priority(monkeypatch):
    explicit = Path("explicit.pt")
    monkeypatch.setattr(settings, "WEIGHTS_PATH", "config.pt")
    monkeypatch.setenv("OZEAN_WEIGHTS", str(explicit))

    assert settings.resolve_weights() == explicit


def test_configured_weights_used_without_environment(monkeypatch):
    configured = Path("configured.pt")
    monkeypatch.setattr(settings, "WEIGHTS_PATH", str(configured))
    monkeypatch.delenv("OZEAN_WEIGHTS", raising=False)

    assert settings.resolve_weights() == configured


def test_missing_weights_returns_none_or_latest(monkeypatch):
    monkeypatch.setattr(settings, "WEIGHTS_PATH", None)
    monkeypatch.delenv("OZEAN_WEIGHTS", raising=False)

    resolved = settings.resolve_weights()
    assert resolved is None or isinstance(resolved, Path)
