"""桌面版入口：启动本地网页服务器并打开浏览器。

打包后：
  Windows: Ozean-v4.exe
  macOS:   由 macOS 机器上的 PyInstaller/app 构建
"""

from __future__ import annotations

import os
import sys
import threading
import time
import webbrowser
from pathlib import Path


def product_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


ROOT = product_root()
os.chdir(ROOT)
os.environ.setdefault("OZEAN_HOST", "127.0.0.1")
os.environ.setdefault("OZEAN_PORT", "8000")

from ozean_v4 import settings  # noqa: E402
from ozean_v4.api.server import make_server  # noqa: E402

WEIGHTS = ROOT / "runs" / "katago_rl" / "large-kl02-s800" / "weights.pt"


def main() -> int:
    if not WEIGHTS.is_file():
        print(f"缺少权重文件：{WEIGHTS}", file=sys.stderr)
        return 1

    port = int(os.environ.get("OZEAN_PORT", "8000"))
    server = make_server(
        host=os.environ.get("OZEAN_HOST", "127.0.0.1"),
        port=port,
        simulations=settings.SIMULATIONS,
        weights_path=WEIGHTS,
        use_guard=settings.USE_GUARD,
        noise=settings.WEB_NOISE,
        noise_epsilon=settings.WEB_NOISE_EPSILON,
        noise_plies=settings.WEB_NOISE_PLIES,
        random_opening=settings.WEB_RANDOM_OPENING,
        opening_radius=settings.WEB_OPENING_RADIUS,
        save_human_games=True,
        human_games_dir=ROOT / "humanplay",
        packages_dir=ROOT,
    )
    host, real_port = server.server_address
    url = f"http://{host}:{real_port}/"
    print(f"Ozean-v4：{url}")
    print("关闭这个窗口即可停止服务。")

    def open_browser() -> None:
        time.sleep(1.5)
        webbrowser.open(url)

    threading.Thread(target=open_browser, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
