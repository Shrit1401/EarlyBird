Stage: Dashboard + Manual Review

Goal
- Keep matching precision high by requiring explicit approval for non-trivial matches.

Tool (v0)
- Streamlit.

Pages (v0)
- Watchlist (top candidates)
- Contract Feed
- Ticker Matches
- Manual Review Queue (accept/reject + notes)
- Settings (API keys, thresholds)

CSV integration (v0)
- Read-only pages load from `data/processed/*.csv`.
- Manual review writes only to `matches_review.csv` (and optionally appends to `run_log.csv`).

Implementation details (v0)
1. Contract Feed
- Load `awards.csv`.
- Filters: date window, min award amount, source.
2. Ticker Matches
- Load `matches_candidates.csv` joined to `matches_review.csv`.
- Sort by match_confidence; show evidence.
3. Manual Review
- Editable table view for `review_status` and `review_notes`.
- Button: "Save decisions" writes back to `matches_review.csv`.
4. Watchlist
- Load `watchlist.csv` and `scored_candidates.csv`.
- Show investability breakdown + materiality ratios + news status.
5. Settings
- Store local config in a file (e.g., `config/local.yaml`) for API keys and thresholds.

Manual review requirements
- Show evidence for match.
- Persist `review_status` and reviewer notes.

Acceptance criteria
- Approved matches feed into investability/scoring.
- Rejected matches do not reappear unless recipient changes.
- You can run the pipeline, then open Streamlit and see the watchlist on your laptop.
