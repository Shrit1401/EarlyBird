from __future__ import annotations

import pandas as pd

from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.paths import paths


def main() -> None:
    p = paths()
    review_path = p.processed_dir / "matches_review.csv"
    archive_path = p.processed_dir / "matches_review_stale_archive.csv"
    cand_path = p.processed_dir / "matches_candidates.csv"

    review = read_csv(review_path)
    candidates = read_csv(cand_path)
    if review.empty or candidates.empty:
        print("missing matches_review.csv or matches_candidates.csv")
        return

    current = set(map(tuple, candidates[["award_uid", "ticker"]].astype(str).to_numpy()))
    mask_current = review[["award_uid", "ticker"]].astype(str).apply(lambda r: tuple(r) in current, axis=1)

    active = review[mask_current].copy()
    stale = review[~mask_current].copy()

    existing_archive = read_csv(archive_path)
    if not existing_archive.empty and not stale.empty:
        archive = pd.concat([existing_archive, stale], ignore_index=True)
        archive = archive.drop_duplicates(subset=["match_uid"], keep="last")
    elif not stale.empty:
        archive = stale
    else:
        archive = existing_archive

    atomic_write_csv(active, review_path)
    atomic_write_csv(archive, archive_path)
    print(f"kept {len(active)} active review rows; archived {len(stale)} stale rows")


if __name__ == "__main__":
    main()
