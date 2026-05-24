Stage: USAspending Historical Pull (Milestone 1)

Goal
- Store ~1000 recent contract awards for enrichment and backtest scaffolding.

Storage model (CSV-backed)
- Raw: write the API response objects to `data/raw/usaspending/<run-date>.ndjson`.
- Processed: upsert flattened rows into `data/processed/awards.csv`.

Script
- `scripts/pull_usaspending.py`

Endpoint
- `POST /api/v2/search/spending_by_award/`

v0 request defaults
- Lookback: last 30 days
- Award type: contracts only
- Amount filter: $1M to $100M
- Recipients: business recipients

Storage
- Raw NDJSON for audit.
- Flattened award rows into `awards.csv`.

Implementation details (v0)
1. Fetch
- Pull by posted/award date window (last 30 days) and page through results.
2. Persist raw
- Append each award JSON object as a single NDJSON line.
- Compute a stable `raw_ref` as `filename:line_number` or `sha1(json_bytes)`.
3. Flatten
- Extract the minimum viable fields (amount, dates, recipient name, agency, description, ids).
4. Upsert
- Define `award_uid = "usaspending:<source_id>"`.
- If `award_uid` exists in `awards.csv`, update `last_seen_at` + any mutable fields.
- If not, append with `first_seen_at` and `last_seen_at`.
5. Fingerprints
- Record a `run_log.csv` row: run_id, started_at, ended_at, source, count_new, count_updated, raw_file.

Acceptance criteria
- 1000 recent awards stored.
- Re-run is idempotent.
- Dashboard can load and display `awards.csv` without errors.
