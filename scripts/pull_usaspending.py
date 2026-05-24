from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv, read_csv, upsert
from earlybird.http import Http
from earlybird.ids import award_uid
from earlybird.paths import paths
from earlybird.providers.usaspending import fetch_spending_by_award
from earlybird.raw_store import write_ndjson


def main() -> None:
    cfg = load_config()
    p = paths()

    http = Http(user_agent=cfg.get("http.user_agent"))
    lookback = int(cfg.get("run.lookback_days_usaspending", 30))
    min_amt = int(cfg.get("run.min_award_amount_usd", 1_000_000))
    max_amt = int(cfg.get("run.max_award_amount_usd", 100_000_000))

    results = fetch_spending_by_award(http, lookback_days=lookback, min_amount=min_amt, max_amount=max_amt, limit=1000)
    ts = datetime.utcnow().strftime("%Y-%m-%d")
    raw_path = p.raw_dir / "usaspending" / f"{ts}.ndjson"
    refs = write_ndjson(raw_path, results)

    rows = []
    for item, ref in zip(results, refs):
        source_id = str(item.get("Award ID") or "").strip()
        if not source_id:
            continue
        rows.append(
            {
                "award_uid": award_uid("usaspending", source_id),
                "source": "usaspending",
                "source_id": source_id,
                "posted_date": pd.NA,
                "award_date": item.get("Period of Performance Start Date") or pd.NA,
                "recipient_name": item.get("Recipient Name") or pd.NA,
                "recipient_uei": item.get("Recipient UEI") or pd.NA,
                "recipient_cage": pd.NA,
                "agency": item.get("Awarding Agency") or pd.NA,
                "sub_agency": item.get("Awarding Sub Agency") or pd.NA,
                "award_amount": item.get("Award Amount") or pd.NA,
                "obligation_amount": item.get("Total Outlays") or pd.NA,
                "potential_total_value": pd.NA,
                "award_type": pd.NA,
                "description": item.get("Description") or pd.NA,
                "first_seen_at": datetime.utcnow().isoformat(),
                "last_seen_at": datetime.utcnow().isoformat(),
                "raw_ref": ref.to_str(),
            }
        )
    df_new = pd.DataFrame(rows)

    awards_path = p.processed_dir / "awards.csv"
    df_existing = read_csv(awards_path)
    if not df_existing.empty:
        # Preserve first_seen_at.
        df_merged = upsert(df_existing, df_new, key_cols=["award_uid"], preserve_cols=["first_seen_at"])
    else:
        df_merged = df_new
    atomic_write_csv(df_merged, awards_path)

    print(f"wrote {len(df_new)} awards to {awards_path}")


if __name__ == "__main__":
    main()
