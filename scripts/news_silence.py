from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.http import Http
from earlybird.news import check_recent_8k
from earlybird.providers.gdelt import gdelt_has_coverage
from earlybird.paths import paths


def main() -> None:
    cfg = load_config()
    p = paths()

    review = read_csv(p.processed_dir / "matches_review.csv")
    candidates = read_csv(p.processed_dir / "matches_candidates.csv")
    if review.empty or candidates.empty:
        print("missing matches_review.csv or matches_candidates.csv")
        return

    approved = review[review["review_status"] == "approved"].copy()
    if approved.empty:
        print("no approved matches")
        return

    merged = approved.merge(candidates, on=["award_uid", "recipient_uid", "ticker"], how="left", suffixes=("", "_cand"))

    http = Http(user_agent=cfg.get("http.user_agent"), timeout_s=15)

    max_tickers = int(cfg.get("news.max_tickers_per_run", 15))
    gdelt_lookback = int(cfg.get("news.gdelt_lookback_days", 7))
    gdelt_max_records = int(cfg.get("news.gdelt_max_records", 10))
    # Cache per ticker to avoid repeated SEC/GDELT calls.
    cache: dict[str, dict[str, str]] = {}
    rows = []
    # Process a bounded number of tickers per run.
    # Prefer larger awards (most likely to matter).
    merged["award_amount_num"] = pd.to_numeric(merged.get("award_amount"), errors="coerce")
    merged.sort_values(by=["award_amount_num"], ascending=False, inplace=True)

    for _, r in merged.iterrows():
        ticker = str(r.get("ticker") or "").strip().upper()
        if not ticker:
            continue

        if ticker not in cache:
            if len(cache) >= max_tickers:
                break
            cik = str(r.get("cik") or "").strip()
            filing_status, detail = check_recent_8k(http, cik, lookback_days=14)
            company_name = str(r.get("company_name") or "").strip()
            media_found, media_detail = gdelt_has_coverage(
                http,
                company_name=company_name,
                ticker=ticker,
                lookback_days=gdelt_lookback,
                max_records=gdelt_max_records,
            )
            cache[ticker] = {
                "press_release_status": "unknown",
                "major_media_status": "found" if media_found else "none",
                "major_media_detail": media_detail,
                "filing_status": filing_status,
                "filing_detail": detail,
                "price_reaction_status": "unknown",
            }

        c = cache[ticker]
        rows.append(
            {
                "candidate_uid": f"{r.get('award_uid')}|{ticker}",
                "award_uid": r.get("award_uid"),
                "ticker": ticker,
                **c,
                "checked_at": datetime.utcnow().isoformat(),
            }
        )
    df = pd.DataFrame(rows)
    out = p.processed_dir / "news_checks.csv"
    atomic_write_csv(df, out)
    print(f"wrote news checks to {out}")


if __name__ == "__main__":
    main()
