from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.investability import compute_investability
from earlybird.paths import paths


def main() -> None:
    cfg = load_config()
    p = paths()

    review = read_csv(p.processed_dir / "matches_review.csv")
    market = read_csv(p.processed_dir / "market_snapshots.csv")
    if review.empty or market.empty:
        print("missing matches_review.csv or market_snapshots.csv")
        return

    approved = review[review["review_status"] == "approved"].copy()
    approved["ticker"] = approved["ticker"].astype(str).str.upper()

    market_latest = market.drop_duplicates(subset=["ticker"], keep="last")
    market_latest["ticker"] = market_latest["ticker"].astype(str).str.upper()
    m = market_latest.set_index("ticker").to_dict(orient="index")

    rows = []
    for _, r in approved.iterrows():
        t = str(r.get("ticker") or "").upper()
        if not t:
            continue
        snap = m.get(t, {})
        match_conf = int(float(r.get("match_confidence") or 0))

        res = compute_investability(
            has_ticker=True,
            match_confidence=match_conf,
            exchange=snap.get("exchange"),
            market_cap=snap.get("market_cap"),
            share_price=snap.get("price"),
            avg_dollar_volume_30d=snap.get("avg_dollar_volume_30d"),
            bid_ask_spread=snap.get("bid_ask_spread"),
            reject_otc=bool(cfg.get("investability.reject_otc", True)),
            min_avg_dollar_volume_30d=float(cfg.get("investability.min_avg_dollar_volume_30d", 100000)),
            min_share_price=float(cfg.get("investability.min_share_price", 1.0)),
            max_bid_ask_spread=float(cfg.get("investability.max_bid_ask_spread", 0.05)),
            max_market_cap=float(cfg.get("investability.max_market_cap", 10_000_000_000)),
        )
        rows.append(
            {
                "ticker": t,
                "checked_at": datetime.utcnow().isoformat(),
                "exchange": snap.get("exchange"),
                "is_public": res.is_public,
                "is_tradable": res.is_tradable,
                "market_cap": snap.get("market_cap"),
                "share_price": snap.get("price"),
                "avg_volume_30d": snap.get("avg_volume_30d"),
                "avg_dollar_volume_30d": snap.get("avg_dollar_volume_30d"),
                "bid_ask_spread": snap.get("bid_ask_spread"),
                "is_otc": res.is_otc,
                "is_penny_stock": res.is_penny_stock,
                "match_confidence": match_conf,
                "investability_score": res.investability_score,
                "reject_reason": res.reject_reason or "",
                "provider_summary": snap.get("provider"),
            }
        )

    df = pd.DataFrame(rows).drop_duplicates(subset=["ticker"], keep="last")
    out = p.processed_dir / "investability_checks.csv"
    atomic_write_csv(df, out)
    print(f"wrote investability checks to {out}")


if __name__ == "__main__":
    main()
