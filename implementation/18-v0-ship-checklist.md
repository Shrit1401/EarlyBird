EarlyBird v0 Ship Checklist

v0 is "shipped" when all boxes are true.

Data ingestion
- USAspending pull runs and is idempotent.
- SAM Opportunities pull runs and is idempotent.
- Every stored record includes source identifier + timestamp.
- Any SAM unrevealed/restricted categories are explicitly excluded from trading/alert workflows.
- All persistence is to local files under `data/` (CSV + raw NDJSON/JSON).

Matching
- Recipient normalization is deterministic and preserves raw + normalized.
- Recipient->ticker candidates are generated with confidence + evidence.
- Manual review queue exists; approvals/rejections persist.

Market + investability
- Market snapshots stored with provider + asof timestamp.
- Investability check runs before any scoring/alerting.
- Investability hard rejects enforced (OTC reject, liquidity min, price min, match verified).
- Investability score computed and stored; gate `>= 70` enforced.

Scoring + alerting
- Materiality ratios computed and stored.
- Signal scoring produces ranked candidates + 0-2 alerts/day target.
- News silence check runs and produces explainable labels.
- Watchlist CSV is produced and visible in the laptop dashboard.

Dashboard
- Streamlit dashboard shows:
  - contract feed
  - ticker matches
  - manual review
  - watchlist

Audit
- For any alert, you can reconstruct:
  - raw source payload
  - match evidence + review status
  - investability inputs + score
  - scoring breakdown
  - news checks

Ops
- One daily run executes end-to-end (cron or equivalent).
- Failures are visible (logs) and do not silently produce partial CSV outputs.
