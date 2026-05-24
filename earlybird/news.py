from __future__ import annotations

from datetime import datetime, timedelta

from .providers.sec import fetch_company_submissions
from .http import Http


def check_recent_8k(http: Http, cik: str, *, lookback_days: int = 14) -> tuple[str, str]:
    """Return (filing_status, detail).

    filing_status:
    - no_8k
    - 8k_found
    - unknown
    """
    if not cik:
        return "unknown", "missing_cik"
    try:
        data = fetch_company_submissions(http, cik)
        filings = (((data.get("filings") or {}).get("recent")) or {})
        forms = filings.get("form") or []
        dates = filings.get("filingDate") or []
        now = datetime.utcnow().date()
        cutoff = now - timedelta(days=lookback_days)
        for form, d in zip(forms, dates):
            if form != "8-K":
                continue
            try:
                fd = datetime.strptime(d, "%Y-%m-%d").date()
            except Exception:
                continue
            if fd >= cutoff:
                return "8k_found", f"8-K filed {d}"
        return "no_8k", "no recent 8-K"
    except Exception as e:
        return "unknown", f"error:{type(e).__name__}"


def classify_news_silence(
    *,
    pr_found: bool | None,
    media_found: bool | None,
    eightk_found: bool | None,
) -> tuple[str, int]:
    """Return (news_status, score_component).

    v0 scoring aligns with: no PR (+8), no 8-K (+4), no major coverage (+3).
    If unknown, treat as 0 for that subpart.
    """
    score = 0
    parts = []

    if pr_found is False:
        score += 8
        parts.append("no_pr")
    elif pr_found is True:
        parts.append("pr_found")
    else:
        parts.append("pr_unknown")

    if eightk_found is False:
        score += 4
        parts.append("no_8k")
    elif eightk_found is True:
        parts.append("8k_found")
    else:
        parts.append("8k_unknown")

    if media_found is False:
        score += 3
        parts.append("no_media")
    elif media_found is True:
        parts.append("media_found")
    else:
        parts.append("media_unknown")

    return "|".join(parts), score
