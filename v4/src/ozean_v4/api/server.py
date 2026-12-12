"""Ozean-v4 的 HTTP 接口：让网页能开局、落子、看棋盘。

设计原则：
  · 服务器保存对局状态（内存里），网页只发“我要下哪”；
  · 接口是 JSON，网页不需要知道 MCTS/网络细节；
  · 每次请求都返回完整局面，前端只负责渲染。

P6/P7 支持两个“模型”：
  · ozean-v4：MCTS + OzeanNet（默认随机权重；可用 OZEAN_WEIGHTS 加载训练权重）；
  · random  ：随机玩家，用于对照/测试。

接口：
  GET  /v1/models                 列出可用模型
  POST /v1/games                 开一局 {model_id, human_color}
  POST /v1/games/<id>/move       人落子 {move:[row,col]}
  GET  /v1/games/<id>            查询局面
  GET  /                          网页
"""

from __future__ import annotations

import json
import os
import random
import time
import uuid

import torch
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from ozean_v4.env.board import (
    BLACK,
    EMPTY,
    SIZE,
    WHITE,
    Position,
    describe,
    is_over,
    legal_moves,
    new_game,
    play,
    winner,
)
from ozean_v4.net.evaluator import NetEvaluator
from ozean_v4.net.model import OzeanNet, load_model
from ozean_v4.model_packages import ModelPackage, load_registry
from ozean_v4.players import MCTSPlayer, RandomPlayer
from ozean_v4 import settings

# 网页静态文件目录：api/server.py → ozean_v4/web
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

MODEL_OZEAN = "ozean-v4"
MODEL_RANDOM = "random"
MODEL_IDS = (MODEL_OZEAN, MODEL_RANDOM)


@dataclass
class Game:
    """服务器内存里的一局棋。

    字段：
      game_id     : 对局 id；
      position    : 当前局面（不可变快照，每次落子替换）；
      human_color : 人执黑还是白；
      model_id    : 电脑用哪个模型；
      player      : 电脑的玩家对象（MCTSPlayer / RandomPlayer）。
    """

    game_id: str
    position: Position
    human_color: int
    model_id: str
    player: object
    engine_move: tuple | None = None
    engine_moves: int = 0
    moves: list[tuple] = field(default_factory=list)
    package_id: str = "legacy"
    weights_path: Path | None = None
    is_random: bool = False
    simulations: int = 600


class GameHTTPServer(ThreadingHTTPServer):
    """带对局表和模型评估器的 HTTP 服务器。"""

    def __init__(
        self,
        address,
        handler,
        *,
        simulations: int = 30,
        weights_path=None,
        use_guard: bool = True,
        noise: bool = False,
        noise_epsilon: float = 0.1,
        noise_plies: int = 10,
        random_opening: bool = False,
        opening_radius: int = 2,
        save_human_games: bool = False,
        human_games_dir=None,
        packages_dir=None,
    ) -> None:
        super().__init__(address, handler)
        self.simulations = simulations
        self.use_guard = use_guard
        self.noise = noise
        self.noise_epsilon = noise_epsilon
        self.noise_plies = noise_plies
        self.random_opening = random_opening
        self.opening_radius = opening_radius
        self.save_human_games = save_human_games
        self.human_games_dir = Path(human_games_dir) if human_games_dir else None

        # 模型包注册表；默认用 settings.PACKAGES_DIR 的父目录（v4/）。
        package_root = Path(packages_dir) if packages_dir else settings.PACKAGES_DIR.parent
        self.packages = load_registry(package_root)
        self._package_cache: dict[str, tuple[ModelPackage, NetEvaluator]] = {}

        # 建网络；如果给了权重文件，就按 state_dict 形状选择架构。
        self.weights_path = Path(weights_path) if weights_path else None
        self.trained = False
        if self.weights_path is not None:
            model = load_model(self.weights_path)
            self.trained = True
        else:
            model = OzeanNet()

        # 所有对局共用一个 NetEvaluator（模型只读，可共享）。
        self.evaluator = NetEvaluator(model)
        # game_id -> Game
        self.games: dict[str, Game] = {}

    def package_runtime(self, package_id: str):
        """懒加载一个模型包；返回 (package, evaluator)。"""
        if package_id in self._package_cache:
            return self._package_cache[package_id]
        package = self.packages[package_id]
        model = load_model(package.weights)
        evaluator = NetEvaluator(model)
        self._package_cache[package_id] = (package, evaluator)
        return package, evaluator


class Handler(BaseHTTPRequestHandler):
    """每个请求的处理逻辑。"""

    server: GameHTTPServer

    # ── 工具方法 ────────────────────────────────────────────────
    def _send_json(self, data, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, message: str, status: int = 400) -> None:
        self._send_json({"error": message}, status=status)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _send_file(self, path: Path) -> None:
        if not path.is_file():
            self._error("文件不存在", 404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", _content_type(path))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # ── GET ────────────────────────────────────────────────────
    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/v1/models":
            self._send_json({
                "models": [
                    {
                        "id": MODEL_OZEAN,
                        "simulations": self.server.simulations,
                        "trained": self.server.trained,
                        "weights": str(self.server.weights_path) if self.server.weights_path else None,
                        "guard": self.server.use_guard,
                    },
                    {"id": MODEL_RANDOM},
                ]
            })
            return

        if path == "/v1/packages":
            items = []
            for package in self.server.packages.values():
                item = package.public()
                item["games"] = len(_package_games(
                    self.server.human_games_dir, package.id
                ))
                items.append(item)
            self._send_json({"packages": items})
            return

        if path.startswith("/v1/packages/") and path.endswith("/games"):
            package_id = path.removeprefix("/v1/packages/").removesuffix("/games")
            if package_id not in self.server.packages:
                self._error("未知模型包", 404)
                return
            games = _package_games(self.server.human_games_dir, package_id)
            self._send_json({"package_id": package_id, "games": games})
            return

        if path.startswith("/v1/games/"):
            game_id = path.removeprefix("/v1/games/")
            game = self.server.games.get(game_id)
            if game is None:
                self._error("对局不存在", 404)
                return
            self._send_json(self._state(game))
            return

        # 静态网页。
        if path in ("/", "/index.html"):
            self._send_file(WEB_DIR / "index.html")
            return
        if path == "/app.js":
            self._send_file(WEB_DIR / "app.js")
            return
        if path == "/style.css":
            self._send_file(WEB_DIR / "style.css")
            return
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        self._error("未知路径", 404)

    # ── POST ───────────────────────────────────────────────────
    def do_POST(self) -> None:
        path = urlparse(self.path).path

        if path == "/v1/games":
            self._create_game()
            return

        if path.startswith("/v1/games/") and path.endswith("/move"):
            game_id = path.removeprefix("/v1/games/").removesuffix("/move")
            self._human_move(game_id)
            return

        self._error("未知路径", 404)

    def _create_game(self) -> None:
        """开一局：校验参数，建 Game；如果人执白，电脑先落子。"""
        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError):
            self._error("请求体不是合法 JSON")
            return

        package_id = body.get("package_id")
        model_id = body.get("model_id")
        human_color = body.get("human_color", BLACK)

        if human_color not in (BLACK, WHITE):
            self._error("human_color 只能是 1（黑）或 2（白）")
            return

        simulations = body.get("simulations")
        if simulations is not None:
            try:
                simulations = int(simulations)
            except (TypeError, ValueError):
                self._error("simulations 必须是整数")
                return
            if not 50 <= simulations <= 5000:
                self._error("simulations 必须在 50~5000 之间")
                return

        # 兼容旧的 model_id；新前端传 package_id。
        if package_id is None:
            if model_id == MODEL_RANDOM:
                package_id = MODEL_RANDOM
            elif model_id in self.server.packages:
                package_id = model_id
            elif model_id in (None, MODEL_OZEAN):
                package_id = "s800" if "s800" in self.server.packages else None
            else:
                package_id = model_id

        game_id = uuid.uuid4().hex

        if package_id == MODEL_RANDOM:
            game = Game(
                game_id=game_id,
                position=new_game(),
                human_color=human_color,
                model_id=MODEL_RANDOM,
                player=RandomPlayer(rng=random.Random(game_id)),
                package_id=MODEL_RANDOM,
                is_random=True,
                simulations=simulations or 0,
            )
        elif package_id in self.server.packages:
            package, evaluator = self.server.package_runtime(package_id)
            game = Game(
                game_id=game_id,
                position=new_game(),
                human_color=human_color,
                model_id=package_id,
                player=MCTSPlayer(
                    evaluator,
                    simulations=simulations or package.simulations,
                    use_guard=package.use_guard,
                    use_vcf=package.use_vcf,
                    vcf_time_ms=settings.VCF_TIME_MS,
                    vcf_depth=settings.VCF_DEPTH,
                    dirichlet_epsilon=self.server.noise_epsilon,
                    rng=random.Random(game_id),
                ),
                package_id=package_id,
                weights_path=package.weights,
                simulations=simulations or package.simulations,
            )
        elif package_id is None and self.server.weights_path is not None:
            # 没有 packages/ 时的旧行为。
            game = Game(
                game_id=game_id,
                position=new_game(),
                human_color=human_color,
                model_id=MODEL_OZEAN,
                player=MCTSPlayer(
                    self.server.evaluator,
                    simulations=simulations or self.server.simulations,
                    use_guard=self.server.use_guard,
                    use_vcf=settings.USE_VCF,
                    vcf_time_ms=settings.VCF_TIME_MS,
                    vcf_depth=settings.VCF_DEPTH,
                    dirichlet_epsilon=self.server.noise_epsilon,
                    rng=random.Random(game_id),
                ),
                package_id="legacy",
                weights_path=self.server.weights_path,
                simulations=simulations or self.server.simulations,
            )
        else:
            self._error(f"未知模型包: {package_id}")
            return

        position = game.position

        # 人执白：电脑执黑，先下一手。
        if human_color == WHITE:
            engine_move = self._engine_choose(game)
            game.position = play(position, engine_move)
            game.engine_move = tuple(engine_move)
            game.moves.append(tuple(engine_move))

        self.server.games[game_id] = game
        self._send_json(self._state(game), status=201)

    def _engine_choose(self, game: Game) -> tuple:
        """电脑选一步；只有前 N 手加根噪声。"""
        use_noise = (
            self.server.noise
            and game.engine_moves < self.server.noise_plies
            and not game.is_random
        )

        move = None

        # 电脑第一手：中心附近随机，避免每局完全相同。
        if (
            self.server.random_opening
            and not game.is_random
            and game.engine_moves == 0
        ):
            candidates = _opening_candidates(
                game.position,
                self.server.opening_radius,
            )
            if candidates:
                rng = random.Random(f"{game.game_id}:opening")
                move = rng.choice(candidates)

        if move is None:
            if not game.is_random:
                move, pi = game.player.choose_with_pi(
                    game.position,
                    add_noise=use_noise,
                )
                if (
                    settings.WEB_OPENING_SAMPLE
                    and game.engine_moves < settings.WEB_OPENING_SAMPLE_PLIES
                ):
                    rng = random.Random(f"{game.game_id}:sample:{game.engine_moves}")
                    move = _sample_top_k(
                        pi,
                        game.position,
                        settings.WEB_OPENING_TOP_K,
                        rng,
                    )
            else:
                move = game.player.choose(game.position)

        game.engine_moves += 1
        return move

    def _human_move(self, game_id: str) -> None:
        """处理人落子；落子后如果没结束，电脑应一手。"""
        game = self.server.games.get(game_id)
        if game is None:
            self._error("对局不存在", 404)
            return
        if is_over(game.position):
            self._error("对局已结束")
            return
        if game.position.turn != game.human_color:
            self._error("还没轮到你")
            return

        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError):
            self._error("请求体不是合法 JSON")
            return

        move = body.get("move")
        if not (isinstance(move, list) and len(move) == 2
                and all(isinstance(v, int) for v in move)):
            self._error("move 必须是 [row, col]")
            return

        try:
            game.position = play(game.position, tuple(move))
            game.moves.append(tuple(move))
        except ValueError as exc:
            self._error(str(exc))
            return

        engine_move = None
        if not is_over(game.position):
            engine_move = self._engine_choose(game)
            game.position = play(game.position, engine_move)
            game.engine_move = tuple(engine_move)
            game.moves.append(tuple(engine_move))

        if is_over(game.position):
            _save_human_game(
                game,
                self.server.human_games_dir,
                weights_path=game.weights_path,
                enabled=self.server.save_human_games,
            )

        self._send_json(self._state(game))

    # ── 局面 JSON ───────────────────────────────────────────────
    def _state(self, game: Game) -> dict:
        """把 Game 转成前端需要的 JSON（棋盘 + 状态 + id）。"""
        return {
            "game_id": game.game_id,
            "model_id": game.model_id,
            "package_id": game.package_id,
            "simulations": game.simulations,
            "human_color": game.human_color,
            "engine_move": list(game.engine_move) if game.engine_move else None,
            "moves": [list(move) for move in game.moves],
            "state": describe(game.position),
        }

    def log_message(self, format, *args) -> None:
        """默认日志太吵；这里静默，避免测试输出刷屏。"""
        return


def _save_human_game(game: Game, directory, *, weights_path=None, enabled=True) -> None:
    """把结束的人机对局写一份 JSON；目录不存在就创建。"""
    if not enabled or directory is None:
        return

    directory = Path(directory) / game.package_id
    directory.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = directory / f"{stamp}-{game.game_id[:8]}.json"

    payload = {
        "game_id": game.game_id,
        "model_id": game.model_id,
        "package_id": game.package_id,
        "simulations": game.simulations,
        "weights": str(weights_path) if weights_path else None,
        "human_color": game.human_color,
        "moves": [list(move) for move in game.moves],
        "plies": len(game.moves),
        "winner": winner(game.position),
        "finished": is_over(game.position),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )



def _package_games(base_dir, package_id: str) -> list[dict]:
    """读取 humanplay/<package_id>/ 下的 JSON，最新的在前。"""
    if base_dir is None:
        return []
    directory = Path(base_dir) / package_id
    if not directory.is_dir():
        return []
    files = sorted(
        directory.glob("*.json"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    games = []
    for path in files[:100]:
        try:
            games.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            continue
    return games



def _sample_top_k(pi, position, k: int, rng: random.Random):
    """从 pi 的前 k 个合法点里随机选一个；战术 one-hot 不会被改。"""
    legal = legal_moves(position)
    ranked = sorted(legal, key=lambda move: pi[move[0] * SIZE + move[1]], reverse=True)
    candidates = [
        move for move in ranked[:k]
        if pi[move[0] * SIZE + move[1]] > 0
    ]
    if len(candidates) <= 1:
        return candidates[0] if candidates else ranked[0]
    return rng.choice(candidates)



def _opening_candidates(position: Position, radius: int) -> list[tuple]:
    """天元附近、仍然空着的点，用于第一手随机开局。"""
    center = SIZE // 2
    candidates = []
    for row in range(SIZE):
        for col in range(SIZE):
            if (
                abs(row - center) <= radius
                and abs(col - center) <= radius
                and position.board[row][col] == EMPTY
            ):
                candidates.append((row, col))
    return candidates


def _ply(position: Position) -> int:
    """当前棋盘上一共有多少颗子。"""
    return sum(
        1 for row in position.board for cell in row if cell != EMPTY
    )


def _content_type(path: Path) -> str:
    """根据后缀给静态文件一个 Content-Type。"""
    suffix = path.suffix.lower()
    if suffix == ".html":
        return "text/html; charset=utf-8"
    if suffix == ".js":
        return "application/javascript; charset=utf-8"
    if suffix == ".css":
        return "text/css; charset=utf-8"
    return "application/octet-stream"


def _load_model_weights(model: OzeanNet, path) -> None:
    """加载权重文件。

    兼容两种格式：
      · weights.pt  ：纯 state_dict（model.save 保存）；
      · checkpoint.pt：{"model": state_dict, "optimizer": ...}（P4/P7 保存）。
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"权重文件不存在: {path}")

    state = torch.load(path, map_location="cpu")
    if isinstance(state, dict) and "model" in state:
        state = state["model"]
    model.load_state_dict(state)


def make_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    *,
    simulations: int = 30,
    weights_path=None,
    use_guard: bool = True,
    noise: bool = False,
    noise_epsilon: float = 0.1,
    noise_plies: int = 10,
    random_opening: bool = False,
    opening_radius: int = 2,
    save_human_games: bool = False,
    human_games_dir=None,
    packages_dir=None,
) -> GameHTTPServer:
    """创建服务器（不启动 serve_forever）。测试用 port=0 拿随机端口。"""
    return GameHTTPServer(
        (host, port),
        Handler,
        simulations=simulations,
        weights_path=weights_path,
        use_guard=use_guard,
        noise=noise,
        noise_epsilon=noise_epsilon,
        noise_plies=noise_plies,
        random_opening=random_opening,
        opening_radius=opening_radius,
        save_human_games=save_human_games,
        human_games_dir=human_games_dir,
        packages_dir=packages_dir,
    )


def main() -> None:
    """启动服务器。

    端口默认 8000；launch.cmd 会通过环境变量 OZEAN_PORT 传入。
    """
    port = int(os.environ.get("OZEAN_PORT", str(settings.PORT)))

    # 权重解析集中在 settings.resolve_weights：
    #   环境变量 OZEAN_WEIGHTS → settings.WEIGHTS_PATH → 自动最新。
    weights = settings.resolve_weights()

    server = make_server(
        host=settings.HOST,
        port=port,
        simulations=settings.SIMULATIONS,
        weights_path=weights,
        use_guard=settings.USE_GUARD,
        noise=settings.WEB_NOISE,
        noise_epsilon=settings.WEB_NOISE_EPSILON,
        noise_plies=settings.WEB_NOISE_PLIES,
        random_opening=settings.WEB_RANDOM_OPENING,
        opening_radius=settings.WEB_OPENING_RADIUS,
        save_human_games=settings.SAVE_HUMAN_GAMES,
        human_games_dir=settings.HUMAN_GAMES_DIR,
        packages_dir=settings.PACKAGES_DIR.parent,
    )
    host, port = server.server_address
    print(f"Ozean-v4 网页：http://{host}:{port}/")
    if server.trained:
        print(f"已加载权重：{server.weights_path}")
    else:
        print("未加载训练权重（随机初始化）")
    print("模型包：" + ", ".join(server.packages) if server.packages else "模型包：无（legacy）")
    print(
        f"模拟次数：{server.simulations}   护栏：{server.use_guard}   "
        f"开局噪声：{server.noise}（前 {server.noise_plies} 手，ε={server.noise_epsilon}）   "
        f"随机开局：{server.random_opening}（半径 {server.opening_radius}）"
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
