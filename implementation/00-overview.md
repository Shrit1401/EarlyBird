EarlyBird v0 Implementation Plan (Laptop-Only, CSV-Backed)

Core thesis: EarlyBird finds public government contract awards before the market fully prices them in.

Product components (v0 scope-first):
- Public contract award data
- Public company matching (high precision)
- Investability check (can you buy/sell safely?)
- Materiality scoring (does the contract matter?)
- News silence detection (is it still quiet?)
- Local dashboard on your laptop (manual review + ranked candidates)

Non-goals (v0): Bloomberg clone, perfect entity resolution, automated trading, options flow, social sentiment, years of backtesting before MVP.

Data sources (public/revealed only):
- SAM.gov Contract Opportunities API: award notices and procurement notices (requires API key)
- SAM.gov Contract Awards API: revealed public awards only (explicitly exclude unrevealed/restricted)
- USAspending API: enrichment + history + backtesting scaffolding (no auth currently)
- SEC EDGAR JSON endpoints: ticker/CIK mapping, filings, revenue facts
- Market data API: price, market cap, volume, exchange, (spread if available)
- News/search API: PR and media detection

Required pipeline order (v0):
New contract award
-> Recipient to public company match
-> Investability check
-> Materiality score
-> News silence check
-> Surface on laptop dashboard (no outbound alerts in v0)

Alert rule (must satisfy all):
1. Recipient maps to a public tradable stock (verified match)
2. Stock is investable (exchange + liquidity + price/spread)
3. Contract is material relative to company size/revenue
4. Market has not obviously noticed yet (news/filings/price reaction quiet)

v0 success metric (daily):
- Top 10 new public contract awards
- Top 10 possible ticker matches
- Top 5 material small-cap candidates
- 0 to 2 high-confidence "watch" candidates (shown in dashboard)

v0 storage constraint
- No SQL database.
- Store all artifacts as CSV (plus raw JSON files for auditability).
- Everything runs locally and is visible on your laptop.
