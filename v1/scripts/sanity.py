"""批量对局 + 异常检测。

跑很多盘，在**每一步落子前**检查三件事：

    ① 我明明能一步成五，却没走          → missed_win（严重）
    ② 走后对方还能做出活四，而我没做四也没赢 → allowed_open_four（严重）
    ③ 对局打到 MAX_PLIES 还是和棋          → long_draw（可疑）

用法：
    python scripts/sanity.py --games 100 --depth 2
    python scripts/sanity.py --games 20 --time-ms 400
"""

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE, Game  # noqa: E402
from gomoku_dp.search import Searcher, candidates, created_wins, find_fatal  # noqa: E402

MAX_PLIES = 150
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def empty_cells(board):
    return [(r, c) for r in range(SIZE) for c in range(SIZE) if board[r][c] == EMPTY]


def opponent_of(p):
    return WHITE if p == BLACK else BLACK


def random_opening(rng, game, moves):
    """随机摆几手开局，保证不连五。"""
    for _ in range(moves):
        if game.status != "playing":
            return
        game.play(*rng.choice(game.legal_moves()))


def critical_cells(board, player):
    """player 只要占到这些点，下一步就能做出活四（两个成五点）。"""
    return [
        (r, c)
        for (r, c) in empty_cells(board)
        if created_wins(board, r, c, player) >= 2
    ]


def play_game(seed, depth, time_ms, opening_moves):
    rng = random.Random(seed)
    game = Game()
    random_opening(rng, game, opening_moves)
    engines = {}
    for side in (BLACK, WHITE):
        engines[side] = (
            Searcher(time_limit_ms=time_ms) if time_ms else Searcher(depth=depth)
        )

    issues = []
    while game.status == "playing" and len(game.history) < MAX_PLIES:
        mover = game.turn
        ply_before = len(game.history)
        engine = engines[mover]

        # ---------- 落子前的检查 ----------
        wins, _ = find_fatal(game.board, mover)
        threats = critical_cells(game.board, opponent_of(mover))

        result = engine.choose(game)
        move = (result["row"], result["col"])
        if move[0] is None:
            issues.append({"type": "no_move", "ply": ply_before})
            break

        if wins and move not in wins:
            issues.append({
                "type": "missed_win", "ply": ply_before,
                "color": "black" if mover == BLACK else "white",
                "played": move, "should_be": wins[0],
            })

        # 自己这一手能不能做成四（反威胁）？
        made_four = created_wins(game.board, move[0], move[1], mover) >= 1

        # ---------- 当场验证：这一手之后，对方还能不能做活四 ----------
        opp = opponent_of(mover)

        def still_threatened(after_move):
            game.board[after_move[0]][after_move[1]] = mover
            bad = bool(critical_cells(game.board, opp))
            game.board[after_move[0]][after_move[1]] = EMPTY
            return bad

        if not wins and not made_four and still_threatened(move):
            # 有没有别的候选能消掉这个威胁？（"能消掉"不等于"能赢"，只说明有棋可下）
            safe = [rc for rc in candidates(game.board, mover) if not still_threatened(rc)]
            issues.append({
                "type": "allowed_open_four",
                "avoidable": bool(safe),
                "ply": ply_before,
                "color": "black" if mover == BLACK else "white",
                "played": move,
                "safe_moves": safe[:3],
            })

        game.play(*move)

    status = game.status
    if status == "playing":
        issues.append({"type": "long_draw", "ply": len(game.history)})

    return {
        "seed": seed,
        "plies": len(game.history),
        "status": status,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--time-ms", type=int, default=0)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--out", default="available_material/experiments/sanity.json")
    args = parser.parse_args()

    results = []
    for i in range(args.games):
        seed = args.seed + i
        opening = 2 + (i % 3)          # 2~4 手开局，增加变化
        results.append(play_game(seed, args.depth, args.time_ms or None, opening))

    counts = {}
    examples = {}
    for r in results:
        for issue in r["issues"]:
            counts[issue["type"]] = counts.get(issue["type"], 0) + 1
            examples.setdefault(issue["type"], []).append({**issue, "seed": r["seed"]})

    avg_plies = sum(r["plies"] for r in results) / max(1, len(results))
    print(f"跑了 {len(results)} 局，平均 {avg_plies:.1f} 手")
    print("异常统计:")
    for kind, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {kind:<14} {n}")
    if not counts:
        print("  （没有发现异常）")

    for kind, items in examples.items():
        print(f"\n{kind} 的前 3 个例子：")
        for item in items[:3]:
            print("   ", item)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"results": results, "counts": counts}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已存 {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
