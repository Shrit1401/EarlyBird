from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from .match_policy import shared_distinctive_token
from .normalize import normalize_org_name


@dataclass(frozen=True)
class MatchCandidate:
    ticker: str
    cik: str | None
    company_name: str
    match_confidence: int
    evidence: str
    match_type: str


def load_aliases(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["recipient_pattern", "ticker", "parent_company", "confidence", "source", "notes", "pattern_normalized"])
    df = pd.read_csv(path, comment="#")
    if df.empty:
        return df
    df = df.fillna("")
    df["pattern_normalized"] = df["recipient_pattern"].astype(str).map(normalize_org_name)
    df["ticker"] = df["ticker"].astype(str).str.upper()
    return df


def generate_candidates(
    recipient_normalized: str,
    sec_companies: pd.DataFrame,
    *,
    limit: int = 15,
    aliases: pd.DataFrame | None = None,
) -> list[MatchCandidate]:
    if not recipient_normalized:
        return []
    if sec_companies.empty:
        return []

    # 1) Manual aliases (highest trust).
    if aliases is not None and not aliases.empty:
        hits = aliases[aliases["pattern_normalized"].apply(lambda p: bool(p) and p in recipient_normalized)]
        if not hits.empty:
            out: list[MatchCandidate] = []
            for _, h in hits.iterrows():
                t = str(h.get("ticker") or "").upper()
                if not t:
                    continue
                # Try to look up company name/cik from SEC list.
                sec_row = sec_companies[sec_companies["ticker"] == t]
                company_name = str(sec_row.iloc[0]["title"]) if not sec_row.empty else t
                cik = str(sec_row.iloc[0]["cik"]) if not sec_row.empty else None
                out.append(
                    MatchCandidate(
                        ticker=t,
                        cik=cik,
                        company_name=company_name,
                        match_confidence=95,
                        evidence=f"manual_alias:{h.get('recipient_pattern')}",
                        match_type="verified_subsidiary",
                    )
                )
            if out:
                return out[:limit]

    # 2) Exact normalized title match.
    exact = sec_companies[sec_companies["normalized_title"] == recipient_normalized]
    if not exact.empty:
        out: list[MatchCandidate] = []
        for _, r in exact.head(limit).iterrows():
            out.append(
                MatchCandidate(
                    ticker=str(r.get("ticker", "")),
                    cik=str(r.get("cik", "")) if pd.notna(r.get("cik")) else None,
                    company_name=str(r.get("title", "")),
                    match_confidence=100,
                    evidence="exact_normalized_title",
                    match_type="direct_public_company",
                )
            )
        return out

    # 3) Distinctive token overlap gate before fuzzy matching.
    #    If there is no shared distinctive token, do not generate candidates.
    #    This blocks generic-word false positives (CAPITAL/GROUP/SOUTHERN/etc).
    has_shared = False
    for _, r in sec_companies.iterrows():
        title_norm = str(r.get("normalized_title", ""))
        ok, _why = shared_distinctive_token(recipient_normalized, title_norm)
        if ok:
            has_shared = True
            break
    if not has_shared:
        return []

    # 4) Fuzzy match (manual review only).
    # Compute token_set_ratio against normalized titles.
    scores = []
    for _, r in sec_companies.iterrows():
        title_norm = str(r.get("normalized_title", ""))
        if not title_norm:
            continue
        ok, _why = shared_distinctive_token(recipient_normalized, title_norm)
        if not ok:
            continue
        s = fuzz.token_set_ratio(recipient_normalized, title_norm)
        if s < 60:
            continue
        scores.append((s, r))
    scores.sort(key=lambda x: x[0], reverse=True)

    out = []
    for s, r in scores[:limit]:
        # v0: fuzzy is never "trusted". It always stays in manual review.
        conf = 50
        out.append(
            MatchCandidate(
                ticker=str(r.get("ticker", "")),
                cik=str(r.get("cik", "")) if pd.notna(r.get("cik")) else None,
                company_name=str(r.get("title", "")),
                match_confidence=conf,
                evidence=f"fuzzy_token_set_ratio={s}",
                match_type="direct_public_company",
            )
        )
    return out
