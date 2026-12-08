"""S9 的测试：统计数字必须和原始数据对得上。"""

from gomoku_v2.arena.stats import summarize, win_rate


def row(result="black_win", plies=10, move_seconds=None, timed_out=None):
    return {
        "result": result,
        "plies": plies,
        "move_seconds": move_seconds if move_seconds is not None else [0.001] * plies,
        "timed_out": timed_out,
    }


def test_empty_input_gives_zeros():
    stats = summarize([])

    assert stats["games"] == 0
    assert stats["avg_plies"] == 0
    assert stats["avg_move_ms"] == 0
    assert win_rate(stats, "black") == 0.0


def test_counts_each_result():
    rows = [row("black_win"), row("black_win"), row("white_win"), row("draw")]

    stats = summarize(rows)

    assert stats["games"] == 4
    assert stats["black_win"] == 2
    assert stats["white_win"] == 1
    assert stats["draw"] == 1


def test_win_rate_uses_all_games_as_denominator():
    rows = [row("black_win"), row("white_win"), row("draw"), row("max_plies")]

    stats = summarize(rows)

    assert win_rate(stats, "black") == 0.25
    assert win_rate(stats, "white") == 0.25


def test_timeouts_are_counted_separately():
    rows = [row("white_win", timed_out="black"), row("black_win")]

    stats = summarize(rows)

    assert stats["timeouts"] == 1
    assert stats["white_win"] == 1


def test_average_plies_and_move_time():
    rows = [row(plies=10), row(plies=20)]

    stats = summarize(rows)

    assert stats["avg_plies"] == 15
    assert round(stats["avg_move_ms"], 3) == 1.0     # 每步 0.001 秒 = 1 毫秒
