from __future__ import annotations

from typing import Any

from ..http import Http


SEC_COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"


def fetch_company_tickers(http: Http) -> dict[str, Any]:
    resp = http.get(SEC_COMPANY_TICKERS_URL)
    return resp.json()


def fetch_company_submissions(http: Http, cik: str) -> dict[str, Any]:
    cik10 = str(cik).strip().lstrip("0").zfill(10)
    url = f"https://data.sec.gov/submissions/CIK{cik10}.json"
    resp = http.get(url)
    return resp.json()
