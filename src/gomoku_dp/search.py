"""搜索：在候选走法里挑一步。

核心是 negamax + alpha-beta：
    negamax     把"我取最大、对手取最小"统一成"始终取最大，分数取负"
    alpha-beta  已经确定没希望的分支，直接不算

评价标准用的是 evaluate()——所以它一定不完美，
搜索的作用就是"多往前看几步"，把评估函数的短视补掉一部分。
"""

from gomoku_dp.evaluate import evaluate_patterns
from gomoku_dp.game import EMPTY, SIZE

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


def candidates(board: list[list[int]], limit: int | None = None) -> list[tuple[int, int]]:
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
    ordered = sorted(near, key=lambda rc: (abs(rc[0] - center) + abs(rc[1] - center)))
    return ordered[:limit]


class Searcher:
    """一次搜索 = 一个对象。顺便统计节点数和剪枝次数，后面做实验要用。"""

    def __init__(self, depth: int = 2, use_pruning: bool = True) -> None:
        self.depth = depth
        self.use_pruning = use_pruning
        self.nodes = 0
        self.cutoffs = 0

    def choose(self, game) -> dict:
        self.nodes = 0
        self.cutoffs = 0

        score, move = self._negamax(game, self.depth, -INF, INF)
        row, col = move if move else (None, None)

        return {
            "row": row,
            "col": col,
            "score": score,
            "depth": self.depth,
            "nodes": self.nodes,
            "cutoffs": self.cutoffs,
        }

    def _negamax(self, game, depth: int, alpha: int, beta: int):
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
            return evaluate_patterns(game.board, game.turn), None

        best_score = -INF
        best_move = None

        for row, col in candidates(game.board, candidate_limit(game.board)):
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
                break

        return best_score, best_move
