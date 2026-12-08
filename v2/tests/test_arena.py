"""S5/S7 的测试：一局能下完、结果自洽、超时判负。"""

import json
import time

from gomoku_v2.arena.play import run
from gomoku_v2.bots.random_player import RandomPlayer
from gomoku_v2.core.result import is_over, winner
from gomoku_v2.core.rules import new_game, play


class SlowPlayer(RandomPlayer):
    """故意睡一会儿，用来触发超时。"""

    def choose(self, position):
        time.sleep(0.05)
        return super().choose(position)


def test_two_random_players_finish_a_game():
    record = run(RandomPlayer(seed=1), RandomPlayer(seed=2))

    assert record.plies > 0
    assert record.result in {"black_win", "white_win", "draw", "max_plies"}
    assert record.timed_out is None
    assert record.move_limit == 30.0
    assert len(record.move_seconds) == record.plies


def test_record_matches_the_final_position():
    record = run(RandomPlayer(seed=3), RandomPlayer(seed=4))
    position = new_game()
    for move in record.moves:
        position = play(position, tuple(move))

    champion = winner(position)
    expected = {1: "black_win", 2: "white_win"}.get(champion, "draw")
    assert record.result in {expected, "max_plies"}
    assert record.plies == len(record.moves)


def test_max_plies_is_respected():
    record = run(RandomPlayer(seed=5), RandomPlayer(seed=6), max_plies=10)

    assert record.plies <= 10
    if record.plies == 10 and not is_over(new_game()):
        assert record.result in {"max_plies", "draw"}


def test_slow_player_loses_on_time():
    record = run(SlowPlayer(seed=7), RandomPlayer(seed=8), move_limit=0.01)

    assert record.timed_out == "black"
    assert record.result == "white_win"
    assert record.plies == 1


def test_record_serialises_to_one_json_line():
    record = run(RandomPlayer(seed=9), RandomPlayer(seed=10))
    line = record.to_jsonl()

    assert "\n" not in line
    data = json.loads(line)
    assert set(data) == {
        "black", "white", "moves", "result", "plies", "seconds",
        "move_limit", "move_seconds", "timed_out",
    }

def test_step_places_one_stone_and_flips_turn():
    from gomoku_v2.arena.play import step
    from gomoku_v2.core.position import BLACK, WHITE

    black = RandomPlayer(seed=11)
    white = RandomPlayer(seed=12)
    position = new_game()

    after = step(position, black, white)

    assert after.turn == WHITE
    assert after.last_move is not None
    row, col = after.last_move
    assert after.board[row][col] == BLACK
    assert position.turn == BLACK           # 旧局面没变
