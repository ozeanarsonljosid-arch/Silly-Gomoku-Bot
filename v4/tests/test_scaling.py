"""战术题和搜索 scaling 的测试。"""

import shutil
import uuid
from pathlib import Path

import pytest

from ozean_v4.env.board import EMPTY, legal_moves
from ozean_v4.net.model import OzeanNet
from ozean_v4.scaling import SearchScalingConfig, run_search_scaling, summarize
from ozean_v4.tactics import build_cases, evaluate_tactics

TEST_RUNS = Path(__file__).resolve().parents[1] / "runs" / "_test"


class ScriptedPlayer:
    def __init__(self, move):
        self.move = move

    def choose(self, position):
        return self.move


class PerCasePlayer:
    """每个局面返回该题的第一个期望落点，用来验证全过的情况。"""

    def __init__(self, cases):
        self.mapping = {
            case.position: next(iter(case.expected))
            for case in cases
        }

    def choose(self, position):
        return self.mapping[position]


def test_all_cases_are_well_formed():
    cases = build_cases()
    assert len(cases) == 8
    assert {case.category for case in cases} == {
        "win", "block_five", "block_three", "make_four"
    }

    for case in cases:
        assert case.expected
        legal = set(legal_moves(case.position))
        for move in case.expected:
            assert case.position.board[move[0]][move[1]] == EMPTY
            assert move in legal


def test_evaluate_tactics_counts_passes():
    cases = build_cases()
    player = PerCasePlayer(cases)

    result = evaluate_tactics(player, cases)

    assert result["total"] == 8
    assert result["passed"] == 8
    assert not result["failures"]
    assert result["by_category"]["win"]["passed"] == 3


def test_evaluate_tactics_all_fail_for_bad_player():
    cases = build_cases()
    player = ScriptedPlayer((14, 14))       # 不在任何期望集合里

    result = evaluate_tactics(player, cases)

    assert result["passed"] == 0
    assert len(result["failures"]) == 8


def test_search_scaling_writes_results():
    run_dir = TEST_RUNS / uuid.uuid4().hex
    weights = run_dir / "weights.pt"
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        OzeanNet().save(weights)

        config = SearchScalingConfig(
            simulations=(1, 2),
            weights_path=str(weights),
            seed=0,
            output_dir=str(run_dir),
        )
        payload = run_search_scaling(config, log=None)

        assert len(payload["results"]) == 2
        assert payload["results"][0]["simulations"] == 1
        assert payload["results"][1]["simulations"] == 2
        assert (run_dir / "search_scaling.json").is_file()
        assert "模拟" in summarize(payload)
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)
        try:
            TEST_RUNS.rmdir()
        except OSError:
            pass


def test_search_scaling_rejects_empty():
    with pytest.raises(ValueError):
        run_search_scaling(SearchScalingConfig(simulations=()), log=None)
