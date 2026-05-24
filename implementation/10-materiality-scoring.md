Stage: Materiality Scoring

Goal
- Measure whether the contract is financially meaningful for the company.

Inputs
- Award amount (prefer funded/obligation when available)
- Market cap
- Revenue (TTM/annual/quarterly when available)

Storage (CSV-backed)
- Write results into `data/processed/scored_candidates.csv` (or a dedicated `materiality_scores.csv` if you prefer separating stages).
- Always store the underlying ratios so you can debug scores:
  - award_to_market_cap
  - award_to_annual_revenue (optional)
  - award_to_quarterly_revenue (optional)

Implementation details (v0)
1. Input set
- Join approved matches (award_uid, ticker) with awards (award_amount) and latest market snapshot (market_cap).
2. Choose award value
- Prefer funded/obligation amount when present.
- If only ceiling/potential value is present, mark `ceiling_only=true` and reject (v0).
3. Compute ratios
- `award_to_market_cap = award_amount / market_cap`.
4. Map to points
- Apply the banded mapping to produce `materiality_score`.
5. Persist
- Write per (award_uid, ticker) candidate row.

Materiality points (0-40) based on award/market-cap
- >30%: +40
- >20%: +32
- >10%: +24
- >5%: +16
- >2%: +8

Additional ratios (compute even if not fully used yet)
- award / annual revenue
- award / quarterly revenue

Hard reject rules
- Reject if award is only a vague ceiling / IDIQ ceiling with no funded amount (when identifiable).

Acceptance criteria
- Ratios match hand-calculations on a small sample.
