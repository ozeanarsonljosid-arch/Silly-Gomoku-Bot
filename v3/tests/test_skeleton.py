"""骨架自检：包能导入、分层都在。"""

import gomoku3
from gomoku3 import play, registry
from gomoku3.api import schemas, server
from gomoku3.engine import decode, guard, search
from gomoku3.env import board, candidates
from gomoku3.models import base
from gomoku3.models.linear import features, model
from gomoku3.players import agent, base as player_base, human, random
from gomoku3.train import linear


def test_package_imports():
    assert gomoku3.__name__ == "gomoku3"


def test_layers_are_importable():
    modules = [
        board, candidates,
        base, model, features,
        guard, search, decode,
        player_base, agent, random, human,
        play, registry,
        linear,
        schemas, server,
    ]
    assert all(module is not None for module in modules)
