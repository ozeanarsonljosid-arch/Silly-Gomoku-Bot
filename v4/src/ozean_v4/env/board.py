"""棋盘、规则、判胜、JSON 视图。

这是 Ozean-v4 的“规则层”：
  · 只处理棋盘和落子，不关心神经网络、不关心搜索；
  · 不依赖 torch，也不 import 包里的任何其他模块；
  · 这样规则可以单独测试，网络/搜索坏了也不会污染规则。

本文件里的所有局面都是“不可变快照”：
  play() 不修改旧局面，而是返回一个新 Position。
  这样搜索、自博弈、回放可以同时持有多个局面而互不影响。
"""

from dataclasses import dataclass

# 棋盘上的三种取值：
#   BLACK = 1 表示黑子
#   WHITE = 2 表示白子
#   EMPTY = 0 表示空位
# 用 0/1/2 而不是字符串，是为了后面编码成张量时直接比较。
BLACK, WHITE, EMPTY = 1, 2, 0

# 棋盘边长：15×15 = 225 个格子。
# 网络 policy 头的 225 个输出，就是按 row * SIZE + col 排列的。
SIZE = 15

# 判断五连时要检查的四个方向：
#   横向：行不变，列 +1
#   纵向：行 +1，列不变
#   主对角线：行 +1，列 +1
#   副对角线：行 +1，列 -1
# 只写“正方向”，数连子时会同时往正、反两个方向数。
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


@dataclass(frozen=True)
class Position:
    """一局棋在某一刻的完整快照。

    字段：
      board     : 15×15 的元组套元组，每个元素是 BLACK/WHITE/EMPTY；
      turn      : 现在轮到谁走，BLACK 或 WHITE；
      last_move : 上一手落在哪，格式 (row, col)；
                  开局时为 None，判胜时只需要检查 last_move。
    """

    board: tuple
    turn: int = BLACK
    last_move: tuple | None = None


def empty_board() -> tuple:
    """返回 15×15 的全空棋盘。

    为什么用 tuple 套 tuple，而不是 list：
      · tuple 不可变，可以作为字典键、可以安全共享；
      · frozen Position 里放可变 list 会破坏“快照不可变”的约定。
    """
    return tuple(tuple(EMPTY for _ in range(SIZE)) for _ in range(SIZE))


def new_game() -> Position:
    """开一局新棋：空盘、黑先、没有上一手。"""
    return Position(board=empty_board(), turn=BLACK, last_move=None)


def play(position: Position, move: tuple) -> Position:
    """在 position 上落一子，返回新局面；旧局面保持不变。

    参数：
      position : 落子前的局面（不会被修改）；
      move     : (row, col)，要落子的位置。

    步骤：
      1. 检查 row/col 是否在 0..14 之内；
      2. 检查该格是否为空；
      3. 复制一份棋盘（list of list，方便修改）；
      4. 把当前行棋方的棋子放进去；
      5. 轮次翻转；
      6. 记录 last_move，返回新的 frozen Position。

    这里抛 ValueError 而不是返回 False：
      非法落子属于调用方 bug，应该尽早暴露。
    """
    row, col = move

    # 越界检查：搜索/网页/自博弈都必须先保证落点在棋盘内。
    if not (0 <= row < SIZE and 0 <= col < SIZE):
        raise ValueError(f"落点越界: ({row}, {col})")

    # 占用检查：同一个格子不能落两次。
    if position.board[row][col] != EMPTY:
        raise ValueError(f"这格已经有子了: ({row}, {col})")

    # 复制成可变结构再改：旧 position.board 仍是原来的 tuple。
    board = [list(line) for line in position.board]
    board[row][col] = position.turn

    # 返回新快照：棋盘、轮次、上一手三个字段一起更新。
    return Position(
        board=tuple(tuple(line) for line in board),
        turn=WHITE if position.turn == BLACK else BLACK,
        last_move=(row, col),
    )


def legal_moves(position: Position) -> list[tuple]:
    """返回所有还能落子的点，按行优先顺序排列。

    顺序很重要：
      · policy 头的 225 个 logits 是按 row * SIZE + col 排列的；
      · 这里按同样的行优先顺序生成合法点，
        后面就能用同一个下标去取 logits。

    神经网络不会“裁剪”候选点：
      MCTS 会考虑所有合法点，只用 policy 先验决定先搜哪里。
    """
    return [
        (row, col)
        for row in range(SIZE)
        for col in range(SIZE)
        if position.board[row][col] == EMPTY
    ]


def _makes_five(board, row: int, col: int, player: int) -> bool:
    """以 (row, col) 为中心，检查四个方向是否连成 5 个 player 的棋子。

    这是一个内部函数：
      · 它假设 (row, col) 上已经是 player 的棋子（或即将放上）；
      · 对每个方向，先数自己这格，再往正、反两个方向各数一遍；
      · 任意方向达到 5 就返回 True。

    注意：
      这里只数“连续同色”，不检查棋盘是否已满、也不检查轮次。
    """
    for drow, dcol in DIRECTIONS:
        # count 从 1 开始：把中心格 (row, col) 自己算进去。
        count = 1

        # sign=1 往正方向数，sign=-1 往反方向数。
        for sign in (1, -1):
            r, c = row + sign * drow, col + sign * dcol

            # 只要还在棋盘内，且格子是 player 的棋子，就继续数。
            while 0 <= r < SIZE and 0 <= c < SIZE and board[r][c] == player:
                count += 1
                r += sign * drow
                c += sign * dcol

        # 任意一个方向达到 5，就是五连。
        if count >= 5:
            return True

    return False


def makes_five(board, move: tuple, player: int) -> bool:
    """假设 player 落在 move，是否会立刻成五。

    给两类调用方用：
      · 规则测试；
      · 搜索/护栏判断“这一步是不是直接赢”。
    """
    row, col = move
    return _makes_five(board, row, col, player)


def winner(position: Position) -> int | None:
    """返回赢家：BLACK / WHITE / None。

    为什么只检查 last_move：
      一盘棋只会在“刚落下的那一手”产生新的五连；
      之前已经判过胜，不会继续落子。
    """
    if position.last_move is None:
        return None

    row, col = position.last_move
    player = position.board[row][col]

    # 如果 last_move 这一手让 player 成五，player 就是赢家；
    # 否则这局还没有赢家。
    return player if _makes_five(position.board, row, col, player) else None


def board_full(position: Position) -> bool:
    """棋盘是否已经没有任何空位。"""
    return all(cell != EMPTY for row in position.board for cell in row)


def is_over(position: Position) -> bool:
    """这一局是否结束：有人五连，或者棋盘已满（和棋）。"""
    return winner(position) is not None or board_full(position)


def describe(position: Position) -> dict:
    """把局面转成给前端/日志用的 JSON 字典。

    返回字段：
      board     : 15×15 的二维 list（JSON 不支持 tuple）；
      turn      : 轮到谁；
      last_move : 上一手坐标或 None；
      status    : "playing" / "black_win" / "white_win" / "draw"；
      winner    : 赢家颜色或 None。
    """
    champion = winner(position)

    if champion == BLACK:
        status = "black_win"
    elif champion == WHITE:
        status = "white_win"
    elif is_over(position):
        # 不是五连，但棋盘满了 → 和棋。
        status = "draw"
    else:
        status = "playing"

    return {
        "board": [list(row) for row in position.board],
        "turn": position.turn,
        "last_move": list(position.last_move) if position.last_move else None,
        "status": status,
        "winner": champion,
    }
