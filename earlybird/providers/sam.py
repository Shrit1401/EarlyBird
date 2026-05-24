from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from ..http import Http


def fetch_opportunities(http: Http, *, api_key: str, lookback_days: int, limit: int = 1000) -> list[dict[str, Any]]:
    # SAM.gov API surface can change; v0 provides a best-effort implementation.
    # If API key is missing, return empty list.
    if not api_key:
        return []

    since = (date.today() - timedelta(days=lookback_days)).isoformat()
    # This endpoint and params are documented by SAM.gov Opportunities API.
    url = "https://api.sam.gov/prod/opportunities/v2/search"
    params = {
        "api_key": api_key,
        "postedFrom": since,
        "postedTo": date.today().isoformat(),
        # v0: we want award notices and related; allow broad type search.
        "limit": min(limit, 1000),
        "offset": 0,
    }
    resp = http.get(url, params=params)
    data = resp.json()
    # Typical response contains `opportunitiesData`.
    return data.get("opportunitiesData") or []
