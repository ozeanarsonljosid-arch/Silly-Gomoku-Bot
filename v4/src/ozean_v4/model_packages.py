"""模型包注册表。

packages/packages.json 只存 id 顺序；
每个 id 目录下的 package.json 存元数据和权重路径。

权重文件仍然在 runs/ 下，不复制。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ModelPackage:
    id: str
    name: str
    description: str
    weights: Path
    simulations: int
    use_guard: bool = True
    use_vcf: bool = True

    def public(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "weights": str(self.weights),
            "simulations": self.simulations,
            "use_guard": self.use_guard,
            "use_vcf": self.use_vcf,
        }


def load_registry(root: Path) -> dict[str, ModelPackage]:
    """读取 packages/packages.json 和各个 package.json。"""
    root = Path(root)
    index_path = root / "packages" / "packages.json"
    if not index_path.is_file():
        return {}

    index = json.loads(index_path.read_text(encoding="utf-8"))
    packages: dict[str, ModelPackage] = {}

    for package_id in index.get("packages", []):
        meta_path = root / "packages" / package_id / "package.json"
        if not meta_path.is_file():
            continue
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        weights = Path(data["weights"])
        if not weights.is_absolute():
            weights = root / weights
        packages[package_id] = ModelPackage(
            id=data.get("id", package_id),
            name=data.get("name", package_id),
            description=data.get("description", ""),
            weights=weights,
            simulations=int(data.get("simulations", 600)),
            use_guard=bool(data.get("use_guard", True)),
            use_vcf=bool(data.get("use_vcf", True)),
        )
    return packages
