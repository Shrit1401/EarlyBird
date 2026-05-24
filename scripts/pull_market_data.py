from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.http import Http
from earlybird.paths import paths
from earlybird.providers.market import best_effort_snapshot


def main() -> None:
    cfg = load_config()
    p = paths()
    review = read_csv(p.processed_dir / "matches_review.csv")
    if review.empty:
        print("no matches_review.csv")
        return

    approved = review[review["review_status"] == "approved"]
    tickers = sorted(set(approved["ticker"].dropna().astype(str).str.upper().tolist()))
    if not tickers:
        print("no approved tickers")
        return

    http = Http(user_agent=cfg.get("http.user_agent"))
    polygon_key = str(cfg.get("market_data.polygon_api_key", "") or "")
    fmp_key = str(cfg.get("market_data.fmp_api_key", "") or "")

    rows = []
    for t in tickers:
        snap = best_effort_snapshot(http, t, polygon_key=polygon_key, fmp_key=fmp_key)
        snap["asof_ts"] = datetime.utcnow().isoformat()
        rows.append(snap)
    df = pd.DataFrame(rows)
    out = p.processed_dir / "market_snapshots.csv"
    atomic_write_csv(df, out)
    print(f"wrote {len(df)} market snapshots to {out}")


if __name__ == "__main__":
    main()
