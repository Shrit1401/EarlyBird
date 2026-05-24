from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def state_dir(self) -> Path:
        return self.data_dir / "state"

    def ensure_dirs(self) -> None:
        for p in [self.raw_dir, self.processed_dir, self.state_dir]:
            p.mkdir(parents=True, exist_ok=True)


def project_root() -> Path:
    # This file lives in earlybird/, so root is one level up.
    return Path(__file__).resolve().parent.parent


def paths() -> Paths:
    p = Paths(root=project_root())
    p.ensure_dirs()
    return p
