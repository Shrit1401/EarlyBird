from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.paths import paths


def main() -> None:
    p = paths()
    review_path = p.processed_dir / "matches_review.csv"
    rev = read_csv(review_path)
    if rev.empty:
        print("no matches_review.csv")
        return

    # v0 convenience: auto-approve exact matches only.
    rev["match_confidence"] = pd.to_numeric(rev.get("match_confidence"), errors="coerce").fillna(0)

    # Ensure text columns are strings.
    for col in ["review_status", "review_notes", "reviewed_at"]:
        if col not in rev.columns:
            rev[col] = ""
    rev["review_status"] = rev["review_status"].fillna("").astype(str)
    rev["review_notes"] = rev["review_notes"].fillna("").astype(str)
    rev["reviewed_at"] = rev["reviewed_at"].fillna("").astype(str)
    mask = (rev["review_status"] == "pending") & (rev["match_confidence"] >= 100)
    n = int(mask.sum())
    if n == 0:
        print("no exact matches to auto-approve")
        return

    rev.loc[mask, "review_status"] = "approved"
    now = datetime.utcnow().isoformat()
    rev.loc[mask & (rev["reviewed_at"] == ""), "reviewed_at"] = now
    atomic_write_csv(rev, review_path)
    print(f"auto-approved {n} exact matches")


if __name__ == "__main__":
    main()
