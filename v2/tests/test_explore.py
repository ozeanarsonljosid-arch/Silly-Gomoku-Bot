"""S17.2 的测试：累计、比例、零步保护、汇总文案。"""

from gomoku_v2.rl.tabular.explore import ExploreStats


def test_starts_at_zero_and_ratio_is_safe():
    stats = ExploreStats()

    assert stats.games == 0
    assert stats.steps == 0
    assert stats.ratio() == 0.0


def test_records_steps_and_explorations():
    stats = ExploreStats()
    for explored in (True, False, False, True):
        stats.record(explored)

    assert stats.steps == 4
    assert stats.explored == 2
    assert stats.ratio() == 0.5


def test_counts_games():
    stats = ExploreStats()
    stats.end_game()
    stats.end_game()

    assert stats.games == 2


def test_summary_mentions_counts_and_percentage():
    stats = ExploreStats()
    stats.record(True)
    stats.record(False)
    stats.record(True)
    stats.end_game()

    text = stats.summary()

    assert "1 局" in text
    assert "3 步" in text
    assert "探索 2 步" in text
    assert "66.7%" in text
