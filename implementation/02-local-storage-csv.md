Local Storage (CSV + Raw JSON)

v0 constraint
- No SQL database.
- Everything persists to local disk in a deterministic folder layout.

Why CSV (and what not to do)
- CSV is fast to iterate with and easy to inspect.
- Do not try to store deeply nested API payloads inside a single CSV cell except for small identifiers.
- Keep raw API payloads as newline-delimited JSON (NDJSON) files for audit/debug.

Folder layout (v0)

data/
  raw/
    usaspending/
      2026-04-28.ndjson
    sam_opportunities/
      2026-04-28.ndjson
    sec/
      company_tickers.json
  processed/
    awards.csv
    recipients.csv
    sec_companies.csv
    matches_candidates.csv
    matches_review.csv
    market_snapshots.csv
    investability_checks.csv
    scored_candidates.csv
    news_checks.csv
    watchlist.csv
  state/
    run_log.csv
    fingerprints.csv

File roles

1. `data/raw/.../*.ndjson`
- Audit trail: exact response objects as received.
- One JSON object per line.
- Filename is the run date (or timestamp for multiple runs/day).

2. `data/processed/*.csv`
- Canonical tables for the dashboard.
- Always include:
  - `source`
  - `source_id` (unique identifier from the source)
  - `first_seen_at` (when EarlyBird first saw it)
  - `last_seen_at` (last time it was re-fetched)
  - `raw_ref` (pointer to raw file + line number or a stable hash)

Idempotency and dedupe (critical in CSV world)

Primary keys (v0)
- Awards: `award_uid = <source>:<source_id>`
- Recipients: `recipient_uid = sha1(normalized_name + optional(uei) + optional(cage))`
- Matches: `match_uid = award_uid + ticker` (or recipient_uid + ticker)
- Market snapshot: `snapshot_uid = ticker + date + provider`

Recommended implementation approach
- Every script:
  - reads the current processed CSV (if exists)
  - computes new rows / updates
  - writes to a temp file
  - atomically replaces the target CSV

Update semantics
- Append-only where possible.
- For "review" tables (manual decisions), never overwrite user-entered columns.
- Prefer a merge strategy:
  - keep existing rows
  - update system-computed columns
  - preserve `review_status`, `review_notes`, `reviewed_at`, `reviewer`.

Minimal schemas (v0)

`awards.csv`
- award_uid
- source
- source_id
- posted_date
- award_date
- recipient_name
- recipient_uei
- recipient_cage
- agency
- sub_agency
- award_amount
- obligation_amount
- potential_total_value
- award_type
- description
- first_seen_at
- last_seen_at
- raw_ref

`matches_review.csv`
- match_uid
- award_uid
- recipient_name
- recipient_normalized
- ticker
- cik
- company_name
- match_type
- match_confidence
- evidence
- review_status (pending|approved|rejected)
- review_notes
- reviewed_at

`investability_checks.csv`
- ticker
- checked_at
- exchange
- is_public
- is_tradable
- market_cap
- share_price
- avg_volume_30d
- avg_dollar_volume_30d
- bid_ask_spread
- is_otc
- is_penny_stock
- match_confidence
- investability_score
- reject_reason
- provider_summary

`scored_candidates.csv`
- candidate_uid (e.g., award_uid + ticker)
- award_uid
- ticker
- investability_score
- materiality_score
- news_silence_score
- contract_quality_score
- obscurity_score
- tradability_score
- signal_score
- award_to_market_cap
- award_to_revenue (optional)
- status (watch|rejected|late|needs_review)
- reasons (pipe-separated)
- scored_at
