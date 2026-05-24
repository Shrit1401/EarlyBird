Stage: Signal Scoring + Candidate Ranking (Milestone 4)

Goal
- Produce a ranked list of candidates and a tiny set of alerts.

Script
- `scripts/score_alerts.py`

Score (0-100)
- Materiality: 40
- Contract quality: 20
- Obscurity (market cap tiers): 15
- News silence: 15
- Tradability (avg dollar volume tiers): 10

Contract quality (0-20) labels (v0 heuristic)
- funded definitive contract: +20
- task/delivery order: +16
- purchase order: +14
- modification: +8
- IDIQ ceiling only: +3
- shared vehicle: +2

Reject before scoring
- match confidence low / not verified
- investability check failed
- private/unknown
- ceiling-only award
- already moved massively / already publicized

Alert threshold
- `signal_score >= 70`

Acceptance criteria
- Daily output: top 20 candidates, 0-2 alerts.

CSV outputs (v0)
- `data/processed/scored_candidates.csv`
  - one row per (award_uid, ticker)
  - includes scoring breakdown + reasons
- `data/processed/watchlist.csv`
  - subset where `signal_score >= threshold`
  - meant to be the "what you look at" list on your laptop

Implementation details (v0)
1. Inputs
- awards.csv (recent)
- matches_review.csv (approved)
- market_snapshots.csv (latest)
- investability_checks.csv (latest)
- news_checks.csv (latest or computed inline)
2. Gate ordering
- Enforce gates in order to keep the list small:
  - approved match
  - investability PASS + score >= 70
  - ceiling-only reject
  - liquidity reject
  - news/price-reaction late reject
3. Score
- Compute components and total.
4. Persist
- Always write scored_candidates rows.
- Write watchlist rows for top-N and for score>=threshold.
