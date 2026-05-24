Stage: Recipient Normalization

Goal
- Normalize recipient names to improve matching while preserving raw values.

Rules (v0)
- Uppercase
- Remove punctuation
- Collapse whitespace
- Remove common suffixes: INC, LLC, CORP, CORPORATION, LTD, CO
- Do not aggressively remove "FEDERAL" or "GOVERNMENT"; keep both raw and normalized so review is possible.

Output
- Write `data/processed/recipients.csv` with:
  - `recipient_uid`
  - `legal_name`
  - `normalized_name`
  - `uei`, `cage` (when present)
- Add `recipient_uid` back onto `awards.csv` as a computed column (join key).

Implementation details (v0)
1. Build recipients table
- Read `awards.csv`.
- Extract unique recipient identities.
- Compute `normalized_name`.
- Compute `recipient_uid` deterministically.
2. Backfill awards
- Left join by best available key (UEI/CAGE first, else normalized name).
- Write updated `awards.csv` preserving existing columns.

Acceptance criteria
- Normalization is deterministic.
- Raw and normalized values are preserved for audit and review.
- `awards.csv` rows have a stable `recipient_uid` for matching.
