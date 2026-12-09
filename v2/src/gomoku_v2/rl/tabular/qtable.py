"""Q 表：键 = 局面字符串 + 落点，值 = 估计分数。

键格式："102100000|4"
    前 9 个字符是 3×3 棋盘（0 空 / 1 黑 / 2 白，按行拼）
    竖线后面是落点编号（0~8，按行）
"""

DEFAULT = 0.0


class QTable:
    """一个"学了多少、值多少"的字典，外加默认值与导入导出。"""

    def __init__(self, data: dict | None = None) -> None:
        self._data: dict[str, float] = dict(data or {})

    def get(self, key: str, default: float = DEFAULT) -> float:
        """查不到就返回 0：0 表示"还不知道"，不是"不好"。"""
        return self._data.get(key, default)

    def set(self, key: str, value: float) -> None:
        """写入；值统一存成 float，避免 int/float 混用。"""
        self._data[key] = float(value)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict:
        """拷一份出来（外部改它不会影响表）。"""
        return dict(self._data)

    @classmethod
    def from_dict(cls, data: dict) -> "QTable":
        """从字典恢复；同样先拷贝。"""
        return cls(data)
