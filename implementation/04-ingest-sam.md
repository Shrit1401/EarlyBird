Stage: SAM.gov Setup + Fresh Pull (Milestone 2)

Sources

1. SAM.gov Contract Opportunities API (published notices)
- Use for award notices + sole source + procurement events.
- Requires API key.

2. SAM.gov Contract Awards API (optional in v0)
- Use only for revealed public awards.
- Explicitly exclude unrevealed/restricted data from any trading/alert workflow.

Scripts
- `scripts/pull_sam_opportunities.py`
- (optional) `scripts/pull_sam_awards.py`

Storage model (CSV-backed)
- Raw: `data/raw/sam_opportunities/<run-date>.ndjson`
- Processed: upsert into `data/processed/awards.csv` with `source='sam_opportunities'`

v0 pull defaults
- Backfill: last 7 days
- Fresh scan: last 24 hours
- Store as `source='sam_opportunities'` (and `sam_contract_awards` only if explicitly revealed/public)

Implementation details (v0)
1. Fetch
- Query for published award notices/sole source notices within window.
2. Persist raw
- Write each returned notice JSON object as an NDJSON line.
3. Normalize into award-like rows
- Use `source_id` = SAM notice id.
- Map key dates (posted/updated), recipient fields if present, agency, synopsis/description.
4. Upsert into `awards.csv`
- `award_uid = "sam_opportunities:<source_id>"`.
- Ensure this does not collide with USAspending ids.
5. Mark limitations
- If SAM record does not include award amount, keep it blank and allow later enrichment.

Acceptance criteria
- Can list "new SAM award notices in last 24h" from DB.
- Each row stores a resolvable source identifier and timestamp.
- All storage is local files; no SQL.
