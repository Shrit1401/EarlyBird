from __future__ import annotations

import re


_PUNCT_RE = re.compile(r"[^A-Z0-9\s]")

_SUFFIXES = {
    "INC",
    "LLC",
    "CORP",
    "CORPORATION",
    "LTD",
    "CO",
    "COMPANY",
}


def normalize_org_name(name: str) -> str:
    if not name:
        return ""
    s = name.upper().strip()
    s = _PUNCT_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    parts = [p for p in s.split(" ") if p and p not in _SUFFIXES]
    return " ".join(parts)
