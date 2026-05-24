Stage: Investability Check (Required Gate)

When it runs
- Immediately after recipient->public company match, before materiality/news scoring.

Purpose
- Answer: "Can I actually buy this stock easily and safely enough?"

Hard rejects (v0)

1. Public ownership
- Reject if no ticker, private, nonprofit, university, government entity, or unclear JV ownership.
- Reject if match is unverified/low confidence.

2. Exchange quality
- Prefer: NYSE, Nasdaq, NYSE American.
- v0 rule: reject OTC completely.

3. Liquidity
- Reject if `avg_dollar_volume_30d < 100,000`.

4. Price / spread
- Reject if `share_price <= 1.00`.
- If `bid_ask_spread` is available: reject if `spread >= 5%`.
- If spread is missing: do not hard reject; set risk flag `spread_unknown` and require stronger liquidity (e.g. >= 250,000) or cap the subscore.

5. Size
- Reject (or hard downscore) if `market_cap > 10B`.
- Best range: $20M to $2B; sweet spot: $50M to $500M.

Investability score (0-100)
- Exchange quality: 20
- Liquidity: 25
- Market cap range: 20
- Share price / spread: 15
- Match confidence: 20

Gate
- Only proceed if:
  - `is_tradable = true`
  - `investability_score >= 70`

Storage
- Always write a row into `data/processed/investability_checks.csv` with `reject_reason` when rejected.

Implementation details (v0)
1. Input set
- Start from approved matches (award_uid, ticker) and pull the latest market snapshot for each ticker.
2. Classify exchange
- Normalize exchange strings into buckets: NASDAQ / NYSE / NYSEAMER / OTC / OTHER.
3. Compute liquidity
- `avg_dollar_volume_30d = avg_volume_30d * share_price`.
4. Compute spread
- If bid/ask available: `spread = (ask - bid) / mid`.
- Else set `spread = null` and record `spread_unknown`.
5. Apply hard rejects
- Produce a single primary `reject_reason` (first failing rule) to keep review simple.
6. Score
- Compute sub-scores and sum to `investability_score`.
7. Persist
- Upsert by (ticker, checked_at_date) or keep latest-per-ticker and overwrite computed fields.

Acceptance criteria
- Every candidate either PASSes or FAILs with a single clear primary reason.
- No alerts can be generated without a PASSed investability check.
