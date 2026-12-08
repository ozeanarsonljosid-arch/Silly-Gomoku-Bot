"""搜索：在候选走法里挑一步。

核心是 negamax + alpha-beta：
    negamax     把"我取最大、对手取最小"统一成"始终取最大，分数取负"
    alpha-beta  已经确定没希望的分支，直接不算

评价标准用的是 evaluate()——所以它一定不完美，
搜索的作用就是"多往前看几步"，把评估函数的短视补掉一部分。
"""

from gomoku_dp.evaluate import evaluate_patterns, evaluate_with_fours
import time

from gomoku_dp.endgame import LOSS as EG_LOSS
from gomoku_dp.endgame import WIN as EG_WIN
from gomoku_dp.endgame import EndgameSolver
from gomoku_dp.game import BLACK, EMPTY, SIZE, WHITE, WIN_LEN

WIN_SCORE = 1_000_000  # 已经连五
INF = 10**9

CANDIDATE_RADIUS = 1  # 只看已有棋子周围 1 格
MAX_CANDIDATES = 24   # 开局的候选上限（空位多的时候）
MIN_CANDIDATES = 8    # 残局的候选下限（空位少的时候）


def candidate_limit(board: list[list[int]]) -> int:
    """随局面收紧的候选上限：空位越少，候选越少。

    为什么可以收紧：棋盘越满，能下的点本来就少，而且此时"精确"更重要——
    把预算留给更深的搜索，而不是摊在大量无意义的点位上。

    为什么用确定性的公式而不是随机：随机会让同一个局面两次给出不同的棋，
    对拍测试（剪枝 vs 不剪枝）和 bug 复现都会失效。
    """
    empty = sum(row.count(EMPTY) for row in board)
    if empty <= 60:
        return MIN_CANDIDATES
    ratio = (empty - 60) / (225 - 60)          # 1.0 → 0.0
    span = MAX_CANDIDATES - MIN_CANDIDATES
    return max(MIN_CANDIDATES, min(MAX_CANDIDATES, round(MIN_CANDIDATES + span * ratio)))


# 一个点上"能连成几子 / 能堵掉对方几子"值多少分（用于给候选排序）
MOVE_WEIGHT = (0, 1, 10, 100, 10_000, 1_000_000)

# 差一子就成五：五子棋里"四"就是这么定义的
RUN_NEEDING_ONE = WIN_LEN - 1
# 两个杀点就"堵不完"了，再多也是赢，排序时不必区分
UNBLOCKABLE = 2
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _run(board, row: int, col: int, drow: int, dcol: int, player: int) -> int:
    """从 (row,col) 出发沿一个方向，数连续的同色子（不含起点）。"""
    count = 0
    r, c = row + drow, col + dcol
    while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
        count += 1
        r += drow
        c += dcol
    return count


def move_priority(board: list[list[int]], row: int, col: int, player: int) -> int:
    """这个点有多要紧：既算"我下这里能连成几子"，也算"能堵掉对方几子"。

    这是"着法排序"的最小版本。没有它，配额会按"离中心近"分配，
    角落的堵点会被挤掉——对方在角落做活三时，引擎会视而不见。
    """
    opponent = WHITE if player == BLACK else BLACK
    score = 0
    for drow, dcol in DIRECTIONS:
        mine = 1 + _run(board, row, col, drow, dcol, player) + _run(board, row, col, -drow, -dcol, player)
        theirs = _run(board, row, col, drow, dcol, opponent) + _run(board, row, col, -drow, -dcol, opponent)
        score += MOVE_WEIGHT[min(mine, 5)] + MOVE_WEIGHT[min(theirs, 5)]
    return score


def _would_win(board: list[list[int]], row: int, col: int, player: int) -> bool:
    """假设 player 落在 (row,col)，是否立刻成五。"""
    for drow, dcol in DIRECTIONS:
        if 1 + _run(board, row, col, drow, dcol, player) + _run(board, row, col, -drow, -dcol, player) >= 5:
            return True
    return False


def _is_empty(board: list[list[int]], row: int, col: int) -> bool:
    """棋盘内、且这一格是空的。"""
    return 0 <= row < SIZE and 0 <= col < SIZE and board[row][col] == EMPTY


def _open_ends(
    board: list[list[int]],
    row: int,
    col: int,
    drow: int,
    dcol: int,
    left: int,
    right: int,
) -> int:
    """一条刚连成的四，两端各再往外一格是不是空的。返回 0 / 1 / 2。

    两边都空 = 活四（两个成五点）；一边空 = 冲四（一个成五点）。
    """
    ends = 0
    if _is_empty(board, row - (left + 1) * drow, col - (left + 1) * dcol):
        ends += 1
    if _is_empty(board, row + (right + 1) * drow, col + (right + 1) * dcol):
        ends += 1
    return ends


def created_wins(board: list[list[int]], row: int, col: int, player: int) -> int:
    """假设 player 落在 (row, col)，这一手能造出几个"成五点"。

    只有三档：
        UNBLOCKABLE(2) —— 成五，或者造出活四（两端都能成五）
        1              —— 造出冲四（只有一端能成五）
        0              —— 其他

    为什么 2 就够：对手一次只能堵一个点，两个杀点就等于赢了。
    """
    kill_points = 0

    for drow, dcol in DIRECTIONS:
        left = _run(board, row, col, -drow, -dcol, player)
        right = _run(board, row, col, drow, dcol, player)
        run_length = 1 + left + right          # 加上我自己这一子

        if run_length >= WIN_LEN:
            return UNBLOCKABLE

        if run_length == RUN_NEEDING_ONE:
            kill_points += _open_ends(board, row, col, drow, dcol, left, right)

    return min(kill_points, UNBLOCKABLE)


def find_fatal(board: list[list[int]], player: int) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """找出所有"致命点"，分两类返回：

        win_now    —— 我下这里立刻成五（能赢就别做别的）
        must_block —— 对方下这里立刻成五（不堵就直接输）

    这两类点是**精确**的，不是启发式：漏掉任何一个，都会下出"看不见的败着"。
    所以它们不受候选上限约束，永远进候选。
    """
    opponent = WHITE if player == BLACK else BLACK
    win_now: list[tuple[int, int]] = []
    must_block: list[tuple[int, int]] = []

    for row in range(SIZE):
        for col in range(SIZE):
            if board[row][col] != EMPTY:
                continue
            if _would_win(board, row, col, player):
                win_now.append((row, col))
            elif _would_win(board, row, col, opponent):
                must_block.append((row, col))

    return win_now, must_block


def candidates(
    board: list[list[int]],
    player: int,
    limit: int | None = None,
    last_move: tuple[int, int] | None = None,
) -> list[tuple[int, int]]:
    """候选走法：已有棋子附近的空点，按"离中心近"排序。

    空棋盘时只有天元一个候选。
    只考虑附近，是让搜索跑得动的前提——全盘 225 个点，深度 2 就要 5 万次评估。
    """
    stones = [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if board[row][col] != EMPTY
    ]
    if not stones:
        return [(SIZE // 2, SIZE // 2)]

    near: set[tuple[int, int]] = set()
    for row, col in stones:
        for drow in range(-CANDIDATE_RADIUS, CANDIDATE_RADIUS + 1):
            for dcol in range(-CANDIDATE_RADIUS, CANDIDATE_RADIUS + 1):
                r, c = row + drow, col + dcol
                if 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == EMPTY:
                    near.add((r, c))

    center = SIZE // 2
    if limit is None:
        limit = candidate_limit(board)

    # ① 致命点不受配额限制：能立刻赢的点、必须堵的点，永远进候选
    win_now, must_block = find_fatal(board, player)
    if win_now:
        return win_now                     # 能立刻赢，别的一概不想

    fatal = set(must_block)
    rest = [rc for rc in near if rc not in fatal]

    def ordering(rc: tuple[int, int]) -> tuple[int, int, int]:
        row, col = rc
        anchor = last_move if last_move else (center, center)
        return (
            -created_wins(board, row, col, player),   # 第一优先：能造出几个杀点
            -move_priority(board, row, col, player),  # 第二：威胁分
            abs(row - anchor[0]) + abs(col - anchor[1]),  # 第三：离最后一手近
        )

    rest.sort(key=ordering)

    # ② 必须堵的排最前，剩下的用配额填满
    room = max(0, limit - len(must_block))
    return list(must_block) + rest[:room]


class Searcher:
    """一次搜索 = 一个对象。顺便统计节点数和剪枝次数，后面做实验要用。"""

    def __init__(
        self,
        depth: int = 2,
        use_pruning: bool = True,
        endgame_limit: int = 10,
        time_limit_ms: int | None = None,
        max_depth: int = 12,
    ) -> None:
        self.depth = depth
        # 迭代加深：给了时间上限就一直加深，直到用完预算；None 表示不启用
        self.time_limit_ms = time_limit_ms
        self.max_depth = max_depth
        self.reached_depth = depth
        self.use_pruning = use_pruning
        self.nodes = 0
        self.cutoffs = 0
        # 空位 ≤ endgame_limit 时改用精确求解（穷举 + 记忆化）。
        # 设 0 表示关闭，只用估值。
        self.endgame = EndgameSolver(endgame_limit) if endgame_limit else None
        self.verdict = None
        # 置换表：同一个局面（哈希相同 + 剩余深度相同）只算一次。
        # 只存"精确值"（本层没有发生剪枝），否则复用了会算错。
        #
        # 默认关闭 —— 实测（深度 3，开剪枝）：命中 9/886，耗时反而 +5%。
        # 原因：α-β 剪掉的正是"会重复"的那部分，两个优化省的是同一批计算。
        # 关掉剪枝时它才划算：命中 3447 次，耗时 5538 → 4136 ms（−25%）。
        # 第 6 关第 2 步（迭代加深）会重新评估，那里深度更高、收益可能转正。
        self.use_tt = False
        self.tt: dict[tuple[int, int], tuple[int, tuple[int, int] | None]] = {}
        self.tt_hits = 0

    def choose(self, game) -> dict:
        self.nodes = 0
        self.cutoffs = 0
        self.tt_hits = 0
        self.verdict = None
        self.reached_depth = 0
        game.rebuild_hash()          # 棋盘可能是外部直接摆的，先把哈希对齐

        # 空位已经很少 → 直接精确求解，不再估分
        if self.endgame is not None:
            exact = self.endgame.solve(game.board, game.turn)
            if exact["result"] is not None and exact["move"] is not None:
                self.verdict = exact["result"]
                return {
                    "row": exact["move"][0],
                    "col": exact["move"][1],
                    "score": WIN_SCORE * self.verdict,
                    "depth": 0,
                    "nodes": 0,
                    "cutoffs": 0,
                    "verdict": self.verdict,
                }

        # 「必堵熔断」：对方下一步就能成五，而我没有成五点
        #   → 这一步只能堵，别的走法一概不看。
        #   这不算启发式：对方要成五时，我只有"堵"或"自己先成五"两条路，
        #   后一条已被上面的 my_wins 排除。
        my_wins, opp_wins = find_fatal(game.board, game.turn)
        must_block = opp_wins if (opp_wins and not my_wins) else None

        if self.time_limit_ms is not None:
            return self._choose_iterative(game, must_block)

        self.reached_depth = self.depth
        score, move = self._negamax(game, self.depth, -INF, INF, must_block)
        row, col = move if move else (None, None)

        return {
            "row": row,
            "col": col,
            "score": score,
            "depth": self.depth,
            "nodes": self.nodes,
            "cutoffs": self.cutoffs,
            "tt_hits": self.tt_hits,
            "verdict": self.verdict,
        }

    def _choose_iterative(self, game, root_moves=None) -> dict:
        """迭代加深：1 层、2 层、3 层……直到时间用完。

        为什么这样做：
          · 时间可控 —— 有硬性上限，不会突然卡住
          · 越算越准 —— 上一层的结果可以给下一层排序用（这里还没接）
          · 随时能停 —— 时间到了就用上一层已经算完的答案
        """
        start = time.perf_counter()
        budget = self.time_limit_ms
        best_score, best_move, reached = -INF, None, 0
        prev_ms = None

        for depth in range(1, self.max_depth + 1):
            used = (time.perf_counter() - start) * 1000
            # 预估：下一层大约是这一层的 4 倍；放不下就别开新层（免得算一半浪费）
            if prev_ms is not None and used + prev_ms * 4 > budget:
                break

            t0 = time.perf_counter()
            score, move = self._negamax(game, depth, -INF, INF, root_moves)
            prev_ms = (time.perf_counter() - t0) * 1000
            best_score, best_move, reached = score, move, depth

            if (time.perf_counter() - start) * 1000 >= budget:
                break

        self.reached_depth = reached
        row, col = best_move if best_move else (None, None)
        return {
            "row": row,
            "col": col,
            "score": best_score,
            "depth": reached,
            "nodes": self.nodes,
            "cutoffs": self.cutoffs,
            "tt_hits": self.tt_hits,
            "verdict": self.verdict,
        }

    def _negamax(self, game, depth: int, alpha: int, beta: int, root_moves=None):
        """返回 (当前走子方的分数, 最佳走法)。

        分数是"轮到走棋这一方"的视角——所以递归返回后要取负。
        """
        self.nodes += 1

        # 已经终局：上一手把棋下完了，所以是「我」输了
        if game.status == "draw":
            return 0, None
        if game.status != "playing":
            # depth 越大，说明越早赢/越晚输，让"快点赢"比"慢慢赢"分高
            return -(WIN_SCORE + depth), None

        if depth == 0:
            # 叶子最贵（一次估值约 0.37 ms），而且重复出现最多 —— 先查表
            if self.use_tt:
                cached = self.tt.get((game.hash, 0))
                if cached is not None:
                    self.tt_hits += 1
                    return cached[0], cached[1]

            if self.endgame is not None:
                exact = self.endgame.solve(game.board, game.turn)
                if exact["result"] is not None:
                    # 精确值：必胜 +WIN_SCORE，必败 −WIN_SCORE，和棋 0
                    return WIN_SCORE * exact["result"], None

            # 扫一遍棋盘，拿回 5 个数字：
            #   value      = 静态净分（我的窗口分 − 对方的）
            #   my_fours   = 我有几个"四"窗口（4 颗我子 + 0 颗敌子）
            #   opp_fours  = 对方有几个
            #   my_threes  = 我有几个"方向"上有三（同方向只算一次）
            #   opp_threes = 对方有几个
            value, my_fours, opp_fours, my_threes, opp_threes = evaluate_with_fours(
                game.board, game.turn
            )

            # 静态分不知道轮到谁走，所以下面四条**按紧急程度**覆盖它。
            # 命中哪条就 return 哪条，后面的不再看。
            #
            # ① 我有四：● ● ● ● ○ 或 ○ ● ● ● ● ○
            #    我下一手就成五 —— 这是已经赢了的局面。
            if my_fours >= 1:
                return WIN_SCORE, None

            # ② 对方有两个四窗口：○ ● ● ● ● ○（活四的两头都成五）
            #    我一手只能堵一头 —— 堵不完，已经输了。
            #    注意是 >= 2：冲四（B ● ● ● ● ○）只有 1 个窗口，堵得住，不算输。
            if opp_fours >= 2:
                return -WIN_SCORE, None

            # ③ 我有两个不同方向的三（横三 + 竖三）：
            #    我把一个三变成活四 → 他堵一头 → 我补另一头成五。
            #    他一手只能应付一个方向 —— 两步之内必胜，所以给半分（50 万）。
            if my_threes >= 2:
                return WIN_SCORE // 2, None

            # ④ 对方有两个方向的三：同一件事反过来看，我要输了。
            if opp_threes >= 2:
                return -WIN_SCORE // 2, None

            # ⑤ 四种致命形状都没有 → 才用静态分
            #    （静态分最多几万，永远压不过上面的 50 万/100 万）

            if self.use_tt:
                self.tt[(game.hash, 0)] = (value, None)
            return value, None

        if self.use_tt:
            cached = self.tt.get((game.hash, depth))
            if cached is not None:
                self.tt_hits += 1
                return cached[0], cached[1]

        best_score = -INF
        best_move = None
        cut = False

        last_move = game.history[-1][:2] if game.history else None
        # 根节点被「必堵熔断」限制时，只试那些点；其余层照常生成候选
        if root_moves:
            moves = root_moves
        else:
            moves = candidates(
                game.board, game.turn, candidate_limit(game.board), last_move
            )

        for row, col in moves:
            game.play(row, col)                                  # 试着走
            score, _ = self._negamax(game, depth - 1, -beta, -alpha)
            game.undo()                                          # 收回来

            score = -score                                       # 换到我的视角
            if score > best_score:
                best_score, best_move = score, (row, col)
            if score > alpha:
                alpha = score
            # 对手已经不可能让我比 beta 更好 → 这条分支没意义了
            if self.use_pruning and alpha >= beta:
                self.cutoffs += 1
                cut = True
                break

        if self.use_tt and not cut:
            # 只有"没被剪枝"的值才是精确值，才能安全地存起来复用
            self.tt[(game.hash, depth)] = (best_score, best_move)

        return best_score, best_move
