from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.paths import paths


def _run(cmd: str) -> None:
    import subprocess

    r = subprocess.run(cmd, shell=True)
    if r.returncode != 0:
        raise SystemExit(r.returncode)


def main() -> None:
    """Run v0 pipeline locally and print a summary.

    This intentionally uses the same scripts you run manually.
    """

    p = paths()
    py = str(p.root / ".venv" / "bin" / "python")

    started = datetime.utcnow().isoformat()

    # Ingest + normalize + map + match
    _run(f"{py} scripts/pull_usaspending.py")
    _run(f"{py} scripts/pull_sam_opportunities.py")
    _run(f"{py} scripts/normalize_recipients.py")
    _run(f"{py} scripts/pull_sec_company_tickers.py")
    _run(f"{py} scripts/match_sec.py")
    _run(f"{py} scripts/auto_approve_exact_matches.py")

    # Enrich + gate + news + score
    _run(f"{py} scripts/pull_market_data.py")
    _run(f"{py} scripts/investability_check.py")
    _run(f"{py} scripts/news_silence.py")
    _run(f"{py} scripts/score_alerts.py")
    _run(f"{py} scripts/clean_stale_review_rows.py")
    _run(f"{py} scripts/run_backtest.py --cutoffs 30,35,40,50,60,70 --hold-days 10 --stop-loss-pct 8")
    _run(f"{py} scripts/run_paper_trader.py --cash 10000 --cutoff 35 --hold-days 10 --stop-loss-pct 8")

    # Buckets
    scored = read_csv(p.processed_dir / "scored_candidates.csv")
    watch = read_csv(p.processed_dir / "watchlist.csv")
    review = read_csv(p.processed_dir / "matches_review.csv")
    inv = read_csv(p.processed_dir / "investability_checks.csv")

    # Manual review bucket should reflect current candidate set, not historical leftovers.
    candidates = read_csv(p.processed_dir / "matches_candidates.csv")
    manual_review = review[review["review_status"] == "pending"].copy()
    if not candidates.empty and not manual_review.empty:
        manual_review = manual_review.merge(
            candidates[["award_uid", "ticker", "recipient_name", "company_name", "match_confidence", "match_reason", "reject_reason", "evidence"]],
            on=["award_uid", "ticker"],
            how="inner",
        )
    rejected = inv[inv.get("is_tradable") == False].copy() if not inv.empty else pd.DataFrame()

    atomic_write_csv(manual_review, p.processed_dir / "bucket_manual_review.csv")
    atomic_write_csv(rejected, p.processed_dir / "bucket_rejected.csv")
    atomic_write_csv(watch, p.processed_dir / "bucket_alerts.csv")

    ended = datetime.utcnow().isoformat()

    print("EARLYBIRD v0 RUN SUMMARY")
    print(f"started_at: {started}")
    print(f"ended_at:   {ended}")
    print(f"awards: {len(read_csv(p.processed_dir / 'awards.csv'))}")
    print(f"match_candidates: {len(read_csv(p.processed_dir / 'matches_candidates.csv'))}")
    print(f"approved_matches: {int((review['review_status']=='approved').sum()) if not review.empty else 0}")
    print(f"investability_rows: {len(inv)}")
    print(f"scored_candidates: {len(scored)}")
    print(f"alerts_bucket (watchlist): {len(watch)}")
    print(f"manual_review_bucket: {len(manual_review)}")
    print(f"rejected_bucket: {len(rejected)}")


if __name__ == "__main__":
    main()
