"""统计"走了多少步、其中多少步是探索"。

为什么单独一个类：
    choose() 已经返回 explored 标志，这里只负责累计与汇总，
    训练循环和网页沙盘都用同一份统计，避免各自数一遍。
"""


class ExploreStats:
    """累计探索比例，可跨多局。"""

    def __init__(self) -> None:
        self.games = 0
        self.steps = 0
        self.explored = 0

    def record(self, explored: bool) -> None:
        """记一步。"""
        self.steps += 1
        if explored:
            self.explored += 1

    def end_game(self) -> None:
        """记一局结束。"""
        self.games += 1

    def ratio(self) -> float:
        """探索步数占总步数的比例；一步没走时返回 0。"""
        return self.explored / self.steps if self.steps else 0.0

    def summary(self) -> str:
        """一句话，给命令行和网页用。"""
        return (f"{self.games} 局 / {self.steps} 步，"
                f"其中探索 {self.explored} 步（{self.ratio():.1%}）")
