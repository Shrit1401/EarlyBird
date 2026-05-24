from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class RawRef:
    file: str
    line: int
    sha1: str

    def to_str(self) -> str:
        return f"{self.file}:{self.line}:{self.sha1}"


def write_ndjson(path: Path, items: Iterable[Any]) -> list[RawRef]:
    path.parent.mkdir(parents=True, exist_ok=True)
    refs: list[RawRef] = []
    line = 0
    with path.open("a", encoding="utf-8") as f:
        for item in items:
            line += 1
            b = json.dumps(item, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
            sha1 = hashlib.sha1(b).hexdigest()
            f.write(b.decode("utf-8"))
            f.write("\n")
            refs.append(RawRef(file=str(path), line=line, sha1=sha1))
    return refs
