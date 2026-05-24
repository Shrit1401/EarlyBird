from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from ..http import Http


def search_gdelt_docs(http: Http, *, query: str, lookback_days: int = 7, max_records: int = 10) -> dict[str, Any]:
    """GDELT 2.1 Doc API search (no key).

    Returns parsed JSON. Caller should handle empty results.
    """
    # GDELT expects YYYYMMDDhhmmss; we use date-only and let it infer.
    # v0: simple "last N days" by using mode=ArtList and a startdatetime.
    # If this proves flaky, we can remove startdatetime and just use maxrecords.
    start_dt = datetime.utcnow() - timedelta(days=lookback_days)
    start = start_dt.strftime("%Y%m%d%H%M%S")
    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    params = {
        "query": query,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": max_records,
        "startdatetime": start,
    }
    resp = http.get(url, params=params)
    return resp.json()


def gdelt_has_coverage(
    http: Http,
    *,
    company_name: str,
    ticker: str | None = None,
    lookback_days: int = 7,
    max_records: int = 10,
) -> tuple[bool, str]:
    """Return (covered, detail)."""
    name = (company_name or "").strip()
    if not name:
        return False, "missing_company_name"

    # Keep query conservative to reduce false positives.
    q = f'"{name}"'
    if ticker:
        q = q + f" OR {ticker}"

    try:
        data = search_gdelt_docs(http, query=q, lookback_days=lookback_days, max_records=max_records)
        arts = data.get("articles") or []
        if not arts:
            return False, "no_articles"
        # Provide a little context (domain + title).
        a0 = arts[0]
        title = a0.get("title") or ""
        domain = a0.get("domain") or ""
        return True, f"example:{domain}::{title[:140]}"
    except Exception as e:
        return False, f"error:{type(e).__name__}"
