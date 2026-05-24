Stage: News Silence Check

Goal
- Confirm the edge: it is still quiet.

Checks (v0)
- Company press release detected? (news/search)
- SEC 8-K detected? (EDGAR)
- Major finance coverage detected? (news/search)
- Price reaction obvious? (simple today return + volume multiple vs baseline)

Outputs
- `news_status`: none_found | pr_found | media_found | unknown
- `filing_status`: no_8k | 8k_found | unknown
- `price_reaction_status`: normal | moved | unknown
- `risk_flags`: array/text

Acceptance criteria
- Each candidate has an explainable label with minimal false "quiet" calls.
