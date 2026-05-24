v0 Execution Runbook (CSV-Backed)

Goal
- One command (or a small sequence) updates local CSVs, then you open Streamlit and review the watchlist.

Configuration (local only)
- Create `config/local.yaml` (not committed if you later add git) with:
  - sam_api_key
  - market_data_keys (polygon, fmp, etc)
  - thresholds (min award, score threshold, liquidity min)
  - run windows (lookback days)

Recommended v0 commands
1. Ingest data
- `python scripts/pull_usaspending.py`
- `python scripts/pull_sam_opportunities.py`
2. Normalize + mapping
- `python scripts/normalize_recipients.py`
- `python scripts/pull_sec_company_tickers.py`
3. Matching + review bootstrap
- `python scripts/match_sec.py`
4. Enrichment
- `python scripts/pull_market_data.py`
- `python scripts/investability_check.py`
5. Scoring
- `python scripts/news_silence.py`
- `python scripts/score_alerts.py`
6. Review
- `streamlit run earlybird/dashboard/app.py`

Operational rules

Idempotency
- Every script must be safe to re-run.
- If a script fails mid-write, it must not corrupt the target CSV (write temp then replace).

Manual review preservation
- Scripts may add new pending matches.
- Scripts must never overwrite `review_status`, `review_notes`, `reviewed_at` for existing rows.

Auditability
- Every processed row should have `raw_ref` pointing back to `data/raw/...`.
- Keep `run_log.csv` up to date with counts and filenames.

Daily workflow
1. Run the pipeline scripts.
2. Open dashboard.
3. Review new matches and approve/reject.
4. Refresh scoring.
5. Read top watch candidates.

Definition of "watch candidate" (v0)
- Approved match
- Investability PASS and score >= 70
- Materiality and news silence pass thresholds
- Not late (no obvious price/news move)
