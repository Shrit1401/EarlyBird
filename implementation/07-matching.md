Stage: Recipient -> Public Company Matching (Milestone 3)

Goal
- Generate high-precision recipient-to-ticker candidates.

Script
- `scripts/match_sec.py`

Matching approach (v0)
- Exact normalized match: 100
- Strong fuzzy match: 85
- Possible fuzzy match: 70
- Weak fuzzy match: 50

Safety gating (v0)
- Downstream scoring/alerts only consider:
  - `match_confidence >= 85`
  - `review_status = approved` unless the match is exact/direct and you explicitly allow auto-approval.

Output
- Write candidate rows to `data/processed/matches_candidates.csv`.
- Maintain a separate human-in-the-loop table `data/processed/matches_review.csv` that the dashboard edits.

Recommended CSV split (v0)
1. `matches_candidates.csv` (system output, safe to regenerate)
- award_uid
- recipient_uid
- recipient_name
- recipient_normalized
- ticker
- cik
- company_name
- match_type
- match_confidence
- evidence
- generated_at

2. `matches_review.csv` (human decisions, never overwrite review columns)
- match_uid
- award_uid
- recipient_uid
- ticker
- match_confidence
- review_status
- review_notes
- reviewed_at

Implementation details (v0)
1. Generate candidates
- For each recent award, join to recipients and sec_companies.
- Produce exact matches first, then fuzzy (bounded) matches.
2. Initialize review rows
- If `matches_review.csv` has no row for (award_uid, ticker), create one with `review_status='pending'`.
- If it exists, keep user fields untouched.
3. Downstream gating
- Only treat a match as usable if:
  - `match_confidence >= 85`
  - `review_status='approved'`

Acceptance criteria
- Produces a "manual review queue" of candidate matches.
- Approved matches persist and are reused.
- Running matching repeatedly does not erase manual decisions.
