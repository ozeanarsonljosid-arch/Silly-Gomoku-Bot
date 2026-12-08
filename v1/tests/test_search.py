"""搜索测试：三件事必须成立。

1. 空盘时下天元（不是乱下）
2. 能一步赢的时候，一定去赢
3. 对方四连的时候，一定去堵 —— 哪怕它堵不完
4. alpha-beta 剪枝不能改变结果：必须和不剪枝一模一样
"""

import random

from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE, Game
from gomoku_dp.search import Searcher, candidates


def blank():
    return Game()


def test_empty_board_plays_the_centre():
    result = Searcher(depth=2).choose(blank())
    assert (result["row"], result["col"]) == (7, 7)


def test_takes_the_winning_move():
    game = blank()
    for col in range(5, 9):          # 黑棋四连，两端空着
        game.board[7][col] = BLACK
    game.turn = BLACK

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) in [(7, 4), (7, 9)]


def test_blocks_the_only_winning_point():
    """黑棋冲四，左边被白子堵死，只剩右边一个点 —— 白棋必须去堵。"""
    game = blank()
    for col in range(5, 9):
        game.board[7][col] = BLACK
    game.board[7][4] = WHITE
    game.turn = WHITE

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) == (7, 9)


def test_candidates_are_empty_cells():
    game = blank()
    game.play(7, 7)
    for row, col in candidates(game.board, game.turn):
        assert game.board[row][col] == EMPTY


def test_pruning_does_not_change_the_result():
    """对拍：同一个局面，剪枝和不剪枝给出的分数必须相同。"""
    rng = random.Random(11)
    positions = []

    for _ in range(2):
        game = blank()
        for _ in range(6):
            game.play(*rng.choice(game.legal_moves()))
        positions.append(game)

    for game in positions:
        pruned = Searcher(depth=2, use_pruning=True).choose(game)
        plain = Searcher(depth=2, use_pruning=False).choose(game)
        assert pruned["score"] == plain["score"], "剪枝改变了结果，说明剪枝写错了"
        assert (pruned["row"], pruned["col"]) == (plain["row"], plain["col"])


def test_nodes_and_cutoffs_are_counted():
    game = blank()
    result = Searcher(depth=2).choose(game)
    assert result["nodes"] > 1
    assert result["cutoffs"] >= 0

def test_blocks_an_open_three():
    """白棋活三（两端都空），黑棋必须去堵一头，否则白棋下一步成活四。"""
    game = blank()
    for col in range(5, 8):
        game.board[7][col] = WHITE
    game.turn = BLACK

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) in [(7, 4), (7, 8)]

# ---------- 候选上限的调度 ----------

def test_candidate_limit_shrinks_as_board_fills():
    from gomoku_dp.game import SIZE
    from gomoku_dp.search import MAX_CANDIDATES, MIN_CANDIDATES, candidate_limit

    empty_board = [[0] * SIZE for _ in range(SIZE)]
    assert candidate_limit(empty_board) == MAX_CANDIDATES

    half = [[0] * SIZE for _ in range(SIZE)]
    for r in range(SIZE):
        for c in range(SIZE):
            if (r + c) % 2 == 0:
                half[r][c] = 1
    assert MIN_CANDIDATES <= candidate_limit(half) <= MAX_CANDIDATES

    full_ish = [[1] * SIZE for _ in range(SIZE)]
    for r in range(4):
        for c in range(SIZE):
            full_ish[r][c] = 0
    assert candidate_limit(full_ish) == MIN_CANDIDATES


def test_candidates_respect_the_limit():
    from gomoku_dp.search import candidates

    game = blank()
    for rc in [(7, 7), (8, 8), (6, 7), (9, 9)]:
        game.play(*rc)
    assert len(candidates(game.board, game.turn, limit=5)) <= 5
    assert len(candidates(game.board, game.turn)) <= 24

def test_blocks_a_corner_open_three():
    """角落的活三也要堵——候选配额不能只按"离中心近"分配。"""
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (2, 3, 4):
        game.board[2][col] = WHITE
    for row, col in [(10, 10), (12, 10), (10, 12)]:
        game.board[row][col] = BLACK
    game.turn = BLACK

    result = Searcher(depth=2).choose(game)
    assert (result["row"], result["col"]) in [(2, 1), (2, 5)]


def test_find_fatal_sees_a_winning_point():
    from gomoku_dp.game import BLACK
    from gomoku_dp.search import find_fatal

    game = blank()
    for col in range(5, 9):
        game.board[7][col] = BLACK
    win_now, _ = find_fatal(game.board, BLACK)
    assert (7, 4) in win_now and (7, 9) in win_now

# ---------- "这一手能造出几个杀点" ----------

def test_created_wins_open_four_is_two():
    from gomoku_dp.game import BLACK
    from gomoku_dp.search import created_wins

    game = blank()
    for col in (5, 6, 7):
        game.board[7][col] = BLACK
    # 下 (7,8)：连成 4，两端 (7,4)/(7,9) 都空 → 两个杀点（活四）
    assert created_wins(game.board, 7, 8, BLACK) == 2


def test_created_wins_closed_four_is_one():
    from gomoku_dp.game import BLACK, WHITE
    from gomoku_dp.search import created_wins

    game = blank()
    for col in (5, 6, 7):
        game.board[7][col] = BLACK
    game.board[7][9] = WHITE          # 右端被堵
    assert created_wins(game.board, 7, 8, BLACK) == 1


def test_created_wins_five_is_top():
    from gomoku_dp.game import BLACK
    from gomoku_dp.search import created_wins

    game = blank()
    for col in (5, 6, 7, 8):
        game.board[7][col] = BLACK
    assert created_wins(game.board, 7, 9, BLACK) == 2


def test_engine_prefers_making_an_open_four():
    """能造活四（两个杀点）时，一定优先于普通走法。"""
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (5, 6, 7):
        game.board[7][col] = BLACK
    for row, col in [(3, 3), (12, 12), (3, 12)]:
        game.board[row][col] = WHITE
    game.turn = BLACK

    result = Searcher(depth=2).choose(game)
    # 下 (7,4) 或 (7,8) 都会造出活四
    assert (result["row"], result["col"]) in [(7, 4), (7, 8)]

# ---------- 残局精确求解接进搜索 ----------

def _dense_board(empties, seed=7):
    """造一个几乎下满、且没有五连的棋盘，再把指定格子清空。"""
    import random as _random
    from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE

    rng = _random.Random(seed)
    board = [[BLACK if rng.random() < 0.5 else WHITE for _ in range(SIZE)] for _ in range(SIZE)]

    def bad_five():
        for r in range(SIZE):
            for c in range(SIZE):
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    n = 1
                    rr, cc = r + dr, c + dc
                    while 0 <= rr < SIZE and 0 <= cc < SIZE and board[rr][cc] == board[r][c]:
                        n += 1
                        rr += dr
                        cc += dc
                    if n >= 5:
                        return (r, c)
        return None

    for _ in range(20000):
        spot = bad_five()
        if spot is None:
            break
        r, c = spot
        board[r][c] = BLACK if board[r][c] == WHITE else WHITE

    for r, c in empties:
        board[r][c] = EMPTY
    return board


def test_engine_uses_the_exact_solver_when_few_cells_remain():
    from gomoku_dp.game import BLACK, EMPTY, SIZE

    empties = [(7, 7), (7, 8), (8, 7), (6, 7), (9, 7)]
    game = blank()
    game.board = _dense_board(empties)
    game.turn = BLACK

    assert sum(row.count(EMPTY) for row in game.board) == len(empties)

    searcher = Searcher(depth=2, endgame_limit=10)
    result = searcher.choose(game)

    assert result["verdict"] is not None            # 走了精确求解
    assert (result["row"], result["col"]) in empties
    assert result["depth"] == 0                     # 没走普通搜索

# ---------- 置换表 ----------

def test_hash_tracks_play_and_undo():
    game = blank()
    assert game.hash == 0
    game.play(7, 7)
    h1 = game.hash
    assert h1 != 0
    game.undo()
    assert game.hash == 0


def test_rebuild_hash_matches_incremental():
    game = blank()
    for rc in [(7, 7), (8, 8), (6, 6)]:
        game.play(*rc)
    incremental = game.hash
    assert game.rebuild_hash() == incremental


def test_transposition_table_does_not_change_the_result():
    game = blank()
    game.play(7, 7); game.play(7, 8); game.play(8, 8); game.play(6, 6)

    plain = Searcher(depth=3, use_pruning=True)
    plain.use_tt = False
    a = plain.choose(game)

    cached = Searcher(depth=3, use_pruning=True)
    cached.use_tt = True
    b = cached.choose(game)

    assert (a["row"], a["col"]) == (b["row"], b["col"])
    assert a["score"] == b["score"]
    assert b["tt_hits"] >= 0

# ---------- 迭代加深 ----------

def test_iterative_deepening_respects_the_budget():
    import time as _time

    game = blank()
    for rc in [(7, 7), (7, 8), (8, 8), (6, 6), (9, 9), (5, 5)]:
        game.play(*rc)

    started = _time.perf_counter()
    result = Searcher(time_limit_ms=200).choose(game)
    elapsed = (_time.perf_counter() - started) * 1000

    assert elapsed < 300                 # 200 的预算，留一点余量
    assert result["depth"] >= 1


def test_iterative_deepening_goes_deeper_with_more_time():
    game = blank()
    for rc in [(7, 7), (7, 8), (8, 8), (6, 6), (9, 9), (5, 5)]:
        game.play(*rc)

    shallow = Searcher(time_limit_ms=120).choose(game)
    deep = Searcher(time_limit_ms=1200).choose(game)
    assert deep["depth"] >= shallow["depth"]


def test_without_a_budget_it_uses_the_fixed_depth():
    game = blank()
    result = Searcher(depth=2).choose(game)
    assert result["depth"] == 2

# ---------- 对方活四/活三：必须当回事 ----------

def test_blocks_a_corner_open_three_at_depth_three():
    """角落活三，深度 3 也必须堵（曾经不堵，是真实 bug）。"""
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (2, 3, 4):
        game.board[2][col] = WHITE
    for row, col in [(10, 10), (12, 12), (10, 12)]:
        game.board[row][col] = BLACK
    game.turn = BLACK
    game.rebuild_hash()

    result = Searcher(depth=3).choose(game)
    assert (result["row"], result["col"]) in [(2, 1), (2, 5)]


def test_opponent_live_four_is_treated_as_lost():
    """对方活四、轮到我走：堵不完，必须是"必输"的量级。"""
    from gomoku_dp.evaluate import WIN_SCORE, evaluate_with_fours
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (5, 6, 7, 8):
        game.board[7][col] = BLACK
    game.turn = WHITE
    game.rebuild_hash()

    _, my_fours, opp_fours, _, _ = evaluate_with_fours(game.board, WHITE)
    assert my_fours == 0
    assert opp_fours >= 2

    result = Searcher(depth=2).choose(game)
    assert result["score"] <= -WIN_SCORE / 2

def test_counts_three_directions_for_a_fork():
    """同一手形成的两个方向的三，要算成两个独立威胁（双活三）。"""
    from gomoku_dp.evaluate import evaluate_with_fours
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    # ↘ 两子 (5,5)(6,6)；↙ 两子 (5,9)(6,8)；交点 (7,7) 落子后两向各成三
    for rc in [(5, 5), (6, 6), (5, 9), (6, 8), (7, 7)]:
        game.board[rc[0]][rc[1]] = BLACK
    game.board[2][2] = WHITE
    game.board[2][3] = WHITE

    _, my_fours, _, _, opp_threes = evaluate_with_fours(game.board, WHITE)
    assert my_fours == 0
    assert opp_threes >= 2         # 黑棋两个方向都有三


def test_double_three_is_scored_as_nearly_won():
    """对方双活三时，叶子分必须是"快输了"的量级，而不是普通的负分。"""
    from gomoku_dp.search import Searcher
    from gomoku_dp.evaluate import WIN_SCORE
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for rc in [(5, 5), (6, 6), (5, 9), (6, 8), (7, 7)]:
        game.board[rc[0]][rc[1]] = BLACK
    game.board[2][2] = WHITE
    game.turn = WHITE
    game.rebuild_hash()

    result = Searcher(depth=1).choose(game)
    assert result["score"] <= -(WIN_SCORE // 2)

# ---------- 必堵熔断：对方要成五时，只许堵 ----------

def test_must_block_when_opponent_can_make_five():
    """深度 1（搜索本身看不见下一步）也必须堵 —— 靠的是根节点的"必堵"规则。"""
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (4, 5, 6, 7):          # 白冲四，成五点只有 (8,8)
        game.board[8][col] = WHITE
    game.board[8][3] = BLACK          # 左端被堵
    for col in (5, 6, 7):             # 黑自己有活三（诱惑它去进攻）
        game.board[5][col] = BLACK
    game.turn = BLACK
    game.rebuild_hash()

    result = Searcher(depth=1).choose(game)
    assert (result["row"], result["col"]) == (8, 8)


def test_own_five_beats_blocking():
    """自己能成五时，先成五，不要堵。"""
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (4, 5, 6, 7):          # 黑自己四连，两端 (9,3)/(9,8) 都能成五
        game.board[9][col] = BLACK
    for col in (4, 5, 6, 7):          # 白也四连
        game.board[8][col] = WHITE
    game.turn = BLACK
    game.rebuild_hash()

    result = Searcher(depth=1).choose(game)
    assert (result["row"], result["col"]) in [(9, 3), (9, 8)]


def test_live_four_against_us_still_returns_a_move():
    """对方活四堵不完，但程序不能崩，也要给出一手。"""
    from gomoku_dp.game import BLACK, WHITE

    game = blank()
    for col in (4, 5, 6, 7):
        game.board[8][col] = WHITE     # 两端都空 = 活四
    game.board[10][10] = BLACK
    game.turn = BLACK
    game.rebuild_hash()

    result = Searcher(depth=1).choose(game)
    assert result["row"] is not None
