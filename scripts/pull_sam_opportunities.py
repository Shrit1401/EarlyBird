from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv, read_csv, upsert
from earlybird.http import Http
from earlybird.ids import award_uid
from earlybird.paths import paths
from earlybird.providers.sam import fetch_opportunities
from earlybird.raw_store import write_ndjson


def main() -> None:
    cfg = load_config()
    p = paths()

    api_key = str(cfg.get("sam.api_key", "") or "").strip()
    http = Http(user_agent=cfg.get("http.user_agent"))
    lookback = int(cfg.get("run.lookback_days_sam", 7))

    results = fetch_opportunities(http, api_key=api_key, lookback_days=lookback, limit=1000)
    ts = datetime.utcnow().strftime("%Y-%m-%d")
    raw_path = p.raw_dir / "sam_opportunities" / f"{ts}.ndjson"
    refs = write_ndjson(raw_path, results)

    rows = []
    for item, ref in zip(results, refs):
        source_id = str(item.get("noticeId") or item.get("solicitationNumber") or "").strip()
        if not source_id:
            continue
        rows.append(
            {
                "award_uid": award_uid("sam_opportunities", source_id),
                "source": "sam_opportunities",
                "source_id": source_id,
                "posted_date": item.get("postedDate") or pd.NA,
                "award_date": item.get("awardDate") or pd.NA,
                "recipient_name": item.get("awardee") or pd.NA,
                "recipient_uei": pd.NA,
                "recipient_cage": pd.NA,
                "agency": (item.get("department") or item.get("agency")) or pd.NA,
                "sub_agency": item.get("subTier") or pd.NA,
                "award_amount": item.get("awardAmount") or pd.NA,
                "obligation_amount": pd.NA,
                "potential_total_value": pd.NA,
                "award_type": item.get("noticeType") or pd.NA,
                "description": item.get("title") or item.get("description") or pd.NA,
                "first_seen_at": datetime.utcnow().isoformat(),
                "last_seen_at": datetime.utcnow().isoformat(),
                "raw_ref": ref.to_str(),
            }
        )
    df_new = pd.DataFrame(rows)

    awards_path = p.processed_dir / "awards.csv"
    df_existing = read_csv(awards_path)
    if not df_existing.empty:
        df_merged = upsert(df_existing, df_new, key_cols=["award_uid"], preserve_cols=["first_seen_at"])
    else:
        df_merged = df_new
    atomic_write_csv(df_merged, awards_path)
    print(f"wrote {len(df_new)} SAM opportunity rows to {awards_path}")


if __name__ == "__main__":
    main()
