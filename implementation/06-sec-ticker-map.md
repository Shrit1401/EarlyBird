Stage: SEC Ticker Map (Milestone 3 input)

Goal
- Build a local mapping of public companies: ticker <-> CIK <-> company title.

Source
- `https://www.sec.gov/files/company_tickers.json`

Script
- `scripts/pull_sec_company_tickers.py`

Storage
- Table: `sec_companies`
  - For CSV v0: `data/processed/sec_companies.csv` with:
    - ticker
    - cik
    - title
    - normalized_title
    - last_refreshed_at

Implementation details (v0)
1. Download
- Respect SEC user-agent requirements (set a descriptive UA in requests).
2. Persist raw
- Store as `data/raw/sec/company_tickers.json`.
3. Normalize and write
- Normalize titles consistently with recipient normalization.
- Write to `sec_companies.csv`.

Acceptance criteria
- Deterministic normalization.
- Fast lookups by ticker and normalized title.
- CSV files are the source of truth (no SQL).
