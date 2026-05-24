from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from ..http import Http


USASPENDING_SEARCH_URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"


def fetch_spending_by_award(http: Http, *, lookback_days: int, min_amount: int, max_amount: int, limit: int = 1000) -> list[dict[str, Any]]:
    # v0: pull recent contract awards. USAspending uses a complex filter schema.
    # We keep this minimal and accept that users may tweak filters later.
    since = (date.today() - timedelta(days=lookback_days)).isoformat()
    payload: dict[str, Any] = {
        "filters": {
            "award_type_codes": ["A", "B", "C", "D"],
            "time_period": [{"start_date": since, "end_date": date.today().isoformat()}],
            "award_amounts": [{"lower_bound": min_amount, "upper_bound": max_amount}],
        },
        "fields": [
            "Award ID",
            "Recipient Name",
            "Recipient UEI",
            "Recipient DUNS",
            "Award Amount",
            "Total Outlays",
            "Period of Performance Current End Date",
            "Period of Performance Start Date",
            "Awarding Agency",
            "Awarding Sub Agency",
            "Description",
            "Last Modified Date",
        ],
        "page": 1,
        "limit": min(limit, 100),
        "sort": "Award Amount",
        "order": "desc",
    }

    out: list[dict[str, Any]] = []
    page = 1
    while len(out) < limit:
        payload["page"] = page
        resp = http.post(USASPENDING_SEARCH_URL, json=payload)
        data = resp.json()
        results = data.get("results") or []
        if not results:
            break
        out.extend(results)
        if len(results) < payload["limit"]:
            break
        page += 1
    return out[:limit]
