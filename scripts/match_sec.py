from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.csv_store import atomic_write_csv, read_csv, upsert
from earlybird.ids import match_uid
from earlybird.matching import generate_candidates, load_aliases
from earlybird.match_policy import should_reject_recipient
from earlybird.paths import paths


def main() -> None:
    p = paths()
    awards = read_csv(p.processed_dir / "awards.csv")
    recipients = read_csv(p.processed_dir / "recipients.csv")
    sec = read_csv(p.processed_dir / "sec_companies.csv")
    if awards.empty or recipients.empty or sec.empty:
        print("missing awards.csv, recipients.csv, or sec_companies.csv")
        return

    rec_map = recipients.set_index("recipient_uid")["normalized_name"].to_dict()
    # Filter SEC companies to common-stock-like tickers.
    sec_filtered = sec
    if "security_ok" in sec.columns:
        sec_filtered = sec[sec["security_ok"] == True].copy()

    aliases = load_aliases(p.root / "manual" / "company_aliases.csv")

    rows = []
    for _, a in awards.iterrows():
        auid = str(a.get("award_uid") or "")
        ruid = str(a.get("recipient_uid") or "")
        if not auid or not ruid:
            continue
        rnorm = rec_map.get(ruid, "")
        rej, rej_reason = should_reject_recipient(rnorm)
        if rej:
            # Record a rejection row for visibility, but do not create review tasks.
            rows.append(
                {
                    "award_uid": auid,
                    "recipient_uid": ruid,
                    "recipient_name": a.get("recipient_name"),
                    "recipient_normalized": rnorm,
                    "ticker": "",
                    "cik": pd.NA,
                    "company_name": "",
                    "match_type": "rejected",
                    "match_confidence": 0,
                    "match_reason": "recipient_reject",
                    "reject_reason": rej_reason,
                    "evidence": "",
                    "generated_at": datetime.utcnow().isoformat(),
                }
            )
            continue

        cands = generate_candidates(rnorm, sec_filtered, aliases=aliases)
        for c in cands:
            rows.append(
                {
                    "award_uid": auid,
                    "recipient_uid": ruid,
                    "recipient_name": a.get("recipient_name"),
                    "recipient_normalized": rnorm,
                    "ticker": c.ticker,
                    "cik": c.cik or pd.NA,
                    "company_name": c.company_name,
                    "match_type": c.match_type,
                    "match_confidence": c.match_confidence,
                    "match_reason": c.evidence.split(":", 1)[0] if c.evidence else "",
                    "reject_reason": "",
                    "evidence": c.evidence,
                    "generated_at": datetime.utcnow().isoformat(),
                }
            )

    candidates = pd.DataFrame(rows)
    # Keep at most one row per (award_uid, ticker). Empty ticker rows are rejections.
    candidates = candidates.drop_duplicates(subset=["award_uid", "ticker"], keep="first")

    # Deduplicate by CIK within the same award when possible (prefer simplest/common ticker).
    if not candidates.empty and "cik" in candidates.columns:
        non_rej = candidates[candidates["ticker"].fillna("") != ""].copy()
        rej = candidates[candidates["ticker"].fillna("") == ""].copy()
        non_rej["ticker_len"] = non_rej["ticker"].astype(str).str.len()
        non_rej.sort_values(by=["match_confidence", "ticker_len"], ascending=[False, True], inplace=True)
        non_rej = non_rej.drop_duplicates(subset=["award_uid", "cik"], keep="first")
        candidates = pd.concat([non_rej.drop(columns=["ticker_len"]), rej], axis=0, ignore_index=True)
    cand_path = p.processed_dir / "matches_candidates.csv"
    atomic_write_csv(candidates, cand_path)

    # Initialize/merge review table, preserving manual columns.
    review_path = p.processed_dir / "matches_review.csv"
    existing = read_csv(review_path)
    review_rows = []
    for _, r in candidates.iterrows():
        auid = str(r.get("award_uid"))
        ticker = str(r.get("ticker"))
        if not ticker:
            continue
        review_rows.append(
            {
                "match_uid": match_uid(auid, ticker),
                "award_uid": auid,
                "recipient_uid": r.get("recipient_uid"),
                "ticker": ticker,
                "match_confidence": r.get("match_confidence"),
                "review_status": "pending",
                "review_notes": "",
                "reviewed_at": pd.NA,
            }
        )
    df_new = pd.DataFrame(review_rows)
    merged = upsert(existing, df_new, key_cols=["match_uid"], preserve_cols=["review_status", "review_notes", "reviewed_at"])
    atomic_write_csv(merged, review_path)
    print(f"wrote {len(candidates)} candidates and updated review table")


if __name__ == "__main__":
    main()
