from __future__ import annotations

import re
from dataclasses import dataclass


GENERIC_TOKENS = {
    "TECHNOLOGY",
    "TECHNOLOGIES",
    "SOLUTIONS",
    "SYSTEM",
    "SYSTEMS",
    "SERVICES",
    "SERVICE",
    "GROUP",
    "CAPITAL",
    "INTERNATIONAL",
    "SCIENCE",
    "EDUCATION",
    "FEDERAL",
    "GOVERNMENT",
    "CORPORATION",
    "CORP",
    "INC",
    "LLC",
    "LTD",
    "HOLDINGS",
    "HOLDING",
    "JOINT",
    "VENTURE",
    "TRUST",
    "UNIVERSITY",
}


RECIPIENT_REJECT_TOKENS = {
    "UNIVERSITY",
    "COLLEGE",
    "FOUNDATION",
    "TRUST",
    "UNION",
    "DEPARTMENT",
    "COUNTY",
    "CITY",
    "STATE",
}


def tokenize(normalized_name: str) -> list[str]:
    return [t for t in (normalized_name or "").upper().split() if t]


def distinctive_tokens(tokens: list[str]) -> set[str]:
    # v0: allow 3+ to support distinctive short brands like GEO, KBR, WYY.
    return {t for t in tokens if len(t) >= 3 and t not in GENERIC_TOKENS and t not in {"THE", "AND", "FOR", "OF"}}


def should_reject_recipient(normalized_name: str) -> tuple[bool, str]:
    toks = set(tokenize(normalized_name))

    if toks & RECIPIENT_REJECT_TOKENS:
        hit = sorted(toks & RECIPIENT_REJECT_TOKENS)[0]
        return True, f"recipient_reject_token:{hit}"

    # JV handling: keep out of auto-matching in v0.
    if "JOINT" in toks and "VENTURE" in toks:
        return True, "recipient_joint_venture"
    if "JV" in toks:
        return True, "recipient_joint_venture"

    return False, ""


_BAD_TICKER_RE = re.compile(r"(-P[A-Z]$)|(-P[A-Z]{1,2}$)")


def is_common_stock_ticker(ticker: str) -> tuple[bool, str]:
    """Heuristic filter to prefer common stock.

    Rejects warrants/units/preferred/baby-bond-ish patterns seen in practice.
    """
    t = (ticker or "").upper().strip()
    if not t:
        return False, "empty_ticker"

    # Preferred share patterns like T-PA, BAC-PK, etc.
    if "-P" in t or _BAD_TICKER_RE.search(t):
        return False, "preferred_share"

    # Warrants/rights/units: common patterns.
    for suf in ("W", "WS", "U", "RT", "R"):
        if t.endswith(suf) and len(t) > len(suf) + 0:
            # Avoid rejecting legit single-letter tickers.
            if len(t) > 1:
                return False, f"non_common_suffix:{suf}"

    for suf in ("BW", "DW"):
        if t.endswith(suf):
            return False, f"derivative_suffix:{suf}"

    # Some providers use dot classes; keep it strict for v0.
    if "." in t:
        return False, "class_dot_ticker"

    return True, ""


def shared_distinctive_token(recipient_normalized: str, company_normalized: str) -> tuple[bool, str]:
    rt = distinctive_tokens(tokenize(recipient_normalized))
    ct = distinctive_tokens(tokenize(company_normalized))
    shared = rt & ct
    if not shared:
        return False, "no_shared_distinctive_token"
    tok = sorted(shared, key=lambda x: (-len(x), x))[0]
    return True, f"shared_token:{tok}"
