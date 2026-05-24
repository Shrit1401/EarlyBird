Stage: Market Data Enrichment

Goal
- Populate price/liquidity/market-cap inputs for investability + scoring.

Provider strategy (v0)
- Use a primary provider with deterministic fallbacks.
- Do not merge providers without precedence rules.

Recommended precedence
- Primary: Polygon (best overall for price/volume/exchange + best chance at bid/ask spread)
- Secondary: Financial Modeling Prep (market cap/fundamentals coverage)
- Tertiary (prototype only): Yahoo (gap filler; not a trusted gating source unless explicitly allowed)

Script
- `scripts/pull_market_data.py`

Fields needed for v0 gating
- exchange
- price
- avg_volume_30d
- avg_dollar_volume_30d
- market_cap
- bid_ask_spread (best-effort)

Storage
- `data/processed/market_snapshots.csv` with `provider` + `asof_ts` to keep an audit trail.

Implementation details (v0)
1. Decide ticker set
- Use only `matches_review.csv` rows that are `approved`.
2. Fetch snapshots
- Fetch current price, 30d avg volume, market cap, exchange.
- Fetch bid/ask quotes if supported (Polygon) to compute spread.
3. Persist
- Upsert by (ticker, date, provider).
- Also write a "best available" consolidated view by (ticker, date) with a `provider_summary`.
4. Missing spread policy
- If spread missing: mark as unknown; do not fail the run.

Acceptance criteria
- For N tickers, writes same-day snapshots and is idempotent.
