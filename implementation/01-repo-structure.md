Repo layout (target)

Create folders early so scripts stay organized:

earlybird/
  ingestion/
  matching/
  scoring/
  alerts/
  dashboard/
  scripts/

For CSV-backed v0, add a dedicated data directory:

data/
  raw/
  processed/
  state/

For v0, it is acceptable to start with:
- `scripts/` as the execution entrypoints
- internal modules under `earlybird/` once code grows

Operating model (v0):
- One scheduled run per day (cron) plus optional manual runs
- Manual review is part of the product (precision-first)

Dashboard model (v0):
- Streamlit runs locally and reads from `data/processed/*.csv`.
- Manual review writes back to `data/processed/matches_review.csv`.
