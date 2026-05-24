from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv
from earlybird.http import Http
from earlybird.normalize import normalize_org_name
from earlybird.paths import paths
from earlybird.providers.sec import fetch_company_tickers


def main() -> None:
    cfg = load_config()
    p = paths()
    http = Http(user_agent=cfg.get("http.user_agent"))

    data = fetch_company_tickers(http)
    raw_path = p.raw_dir / "sec" / "company_tickers.json"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    import json

    raw_path.write_text(json.dumps(data, ensure_ascii=True), encoding="utf-8")

    rows = []
    for _, r in data.items():
        title = str(r.get("title") or "")
        ticker = str(r.get("ticker") or "").upper()
        rows.append(
            {
                "ticker": ticker,
                "cik": str(r.get("cik_str") or ""),
                "title": title,
                "normalized_title": normalize_org_name(title),
                "security_ok": True,
                "last_refreshed_at": datetime.utcnow().isoformat(),
            }
        )
    df = pd.DataFrame(rows)

    # Prefer common stock tickers in v0.
    from earlybird.match_policy import is_common_stock_ticker

    ok = []
    reason = []
    for t in df["ticker"].fillna("").astype(str).tolist():
        is_ok, why = is_common_stock_ticker(t)
        ok.append(bool(is_ok))
        reason.append(why)
    df["security_ok"] = ok
    df["security_reject_reason"] = reason
    out_path = p.processed_dir / "sec_companies.csv"
    atomic_write_csv(df, out_path)
    print(f"wrote {len(df)} sec companies to {out_path}")


if __name__ == "__main__":
    main()
