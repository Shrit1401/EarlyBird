from __future__ import annotations

import hashlib


def sha1_hex(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


def award_uid(source: str, source_id: str) -> str:
    return f"{source}:{source_id}"


def recipient_uid(normalized_name: str, uei: str | None = None, cage: str | None = None) -> str:
    base = normalized_name.strip().upper()
    if uei:
        base += f"|UEI:{uei.strip().upper()}"
    if cage:
        base += f"|CAGE:{cage.strip().upper()}"
    return sha1_hex(base)


def match_uid(award_uid: str, ticker: str) -> str:
    return sha1_hex(f"{award_uid}|{ticker.strip().upper()}")
