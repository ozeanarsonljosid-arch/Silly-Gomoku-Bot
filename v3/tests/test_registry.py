"""registry.py 的测试：模型列表、玩家构造、未知 id。"""

from gomoku3 import registry
from gomoku3.players.agent import Agent
from gomoku3.players.random import RandomPlayer


def test_list_models_contains_linear_and_random():
    ids = {entry["id"] for entry in registry.list_models()}
    assert "linear-v3-default" in ids
    assert "random" in ids


def test_linear_entry_exposes_its_search_config():
    entry = next(item for item in registry.list_models()
                 if item["id"] == "linear-v3-default")
    assert entry["strategy"] == "search"
    assert entry["sample_search"] is True
    assert entry["budget_ms"] > 0


def test_linear_model_builds_an_agent_with_64_weights():
    player = registry.build_player("linear-v3-default", strategy="greedy")
    assert isinstance(player, Agent)
    assert player.strategy == "greedy"
    assert len(player.model.weights) == 64


def test_random_player_is_not_a_model():
    player = registry.build_player("random")
    assert isinstance(player, RandomPlayer)


def test_unknown_model_returns_none():
    assert registry.build_player("does-not-exist") is None

def test_trained_model_is_registered_and_loads():
    entry = next((item for item in registry.list_models() if item["id"] == "v3-trained-01"), None)
    assert entry is not None
    player = registry.build_player("v3-trained-01", strategy="greedy")
    assert player is not None
    assert len(player.model.weights) == 64
