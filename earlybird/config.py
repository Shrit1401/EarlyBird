from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .paths import project_root


@dataclass(frozen=True)
class Config:
    raw: dict[str, Any]

    def get(self, path: str, default: Any = None) -> Any:
        cur: Any = self.raw
        for part in path.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur


def load_config(path: Path | None = None) -> Config:
    if path is None:
        path = project_root() / "config" / "local.yaml"
    if not path.exists():
        return Config(raw={})
    return Config(raw=yaml.safe_load(path.read_text("utf-8")) or {})
