# EarlyBird — The Idea

## Core Thesis

The US federal government publishes every contract it awards — the recipient company, the dollar amount, the agency, the contract type — on USASpending.gov, within days of the award. This data is completely public. Most of the market ignores it.

When a small or mid-cap public company wins a material government contract, that contract represents real, future revenue. But if the company hasn't issued a press release, hasn't filed an 8-K, and the trade press hasn't picked it up yet, the stock price likely hasn't moved. That gap — between the award date and the moment the market prices it in — is the trade.

EarlyBird is a pipeline that systematically finds those gaps every day.

---

## The Information Edge

Government contract data has a few properties that make it uniquely exploitable:

- **It's public but not watched.** Thousands of awards are published daily. No retail investor is reading them. Even most institutional desks aren't systematically monitoring USASpending.
- **It's official and binding.** Unlike rumor or analyst speculation, a contract award is real committed government spend.
- **It has a delay.** Companies are not legally required to disclose routine contract wins via 8-K unless they're material under SEC rules. Many smaller companies simply don't bother with a press release.
- **It's quantifiable.** You know the dollar amount. You know the market cap. You can calculate materiality precisely.

The edge shrinks once information propagates — once the company PRs the win, once an 8-K hits EDGAR, once a trade publication covers it. EarlyBird's job is to find awards before any of that happens.

---

## What the Pipeline Does

### 1. Pull Contract Awards
Fetches recent awards from USASpending.gov daily. Each award includes the recipient entity name, award amount, obligated amount, contract type, awarding agency, and date.

### 2. Pull SAM Opportunities (optional)
SAM.gov publishes active procurement solicitations. This is a forward-looking signal — companies that are bidding on large contracts may be worth watching before the award is even made.

### 3. Normalize Recipients
Government databases use inconsistent entity names ("LOCKHEED MARTIN CORPORATION", "LOCKHEED MARTIN CORP", "LMC"). A normalization layer strips legal suffixes, punctuation, and noise to create a canonical form for matching.

### 4. Match to SEC Companies
This is the hardest and most critical step. The pipeline matches normalized recipient names against the full SEC company ticker list (~10,000 public companies) using a three-tier approach:

- **Manual aliases** — a hand-curated table that maps known subsidiary/division names to the right parent ticker (e.g., "Sikorsky Aircraft" → LMT). Confidence: 95.
- **Exact normalized match** — if the normalized recipient name exactly equals a normalized SEC company name. Confidence: 100.
- **Fuzzy matching** — token-set ratio via rapidfuzz, gated by a distinctive-token check to prevent false positives on generic words like "CAPITAL", "GROUP", "SOUTHERN". Confidence: 50 (manual review required).

Fuzzy matches never auto-approve — they stay in a manual review queue in the Streamlit dashboard.

### 5. Investability Check
Not every matched public company is actually tradeable. The investability filter rejects:

- Match confidence below 85
- OTC/pink sheet stocks (configurable)
- Penny stocks (share price too low)
- Illiquid names (30-day average dollar volume below threshold)
- Market cap too high (large caps already have analyst coverage — no edge)
- Bid-ask spread too wide (can't enter/exit cleanly)

Passing companies receive an investability score (0–100) based on exchange quality, liquidity depth, market cap range, share price, spread, and match confidence.

### 6. News Silence Check
For each matched company, the pipeline checks whether the contract win has already been disclosed:

- **8-K filing check** — queries SEC EDGAR for 8-Ks filed in the last 14 days. If an 8-K exists, the company has already disclosed the win.
- **Press release check** — searches for recent PR activity.
- **Media coverage check** — checks for major publication coverage.

A "news silent" award — no PR, no 8-K, no media — scores up to 15 bonus points. Once any of these triggers, the information edge is degrading.

### 7. Score Alerts

The final score combines four components:

| Component | Max Points | What it measures |
|---|---|---|
| **Materiality** | 40 | Award $ as % of company market cap. >30% of market cap = 40 pts |
| **Contract quality** | 20 | Funded definitive award (20) > task order (16) > IDIQ (12) > modification (8) |
| **Obscurity** | 15 | Smaller market cap = less analyst coverage = more edge |
| **Tradability** | 10 | Adequate dollar volume to enter/exit |
| **News silence** | 15 | No PR (+8), no 8-K (+4), no media (+3) |

A score in the high range (60+) means: a real funded contract, material relative to the company's size, in a small/mid-cap that flies under the radar, with no public disclosure yet.

### 8. Watchlist
Scored candidates above a threshold land in `data/processed/watchlist.csv` and appear on the Streamlit dashboard. This is the actionable output — a ranked list of tickers to research and potentially trade.

---

## The Trade Setup

A high-scoring EarlyBird alert typically looks like this:

- Small-cap company ($50M–$500M market cap) wins a contract worth 10–30%+ of their market cap
- Contract type is a funded definitive award or task order (real obligated money, not just a ceiling)
- No 8-K filed, no press release, no coverage
- Stock is liquid enough to enter and exit without moving the price

The trade thesis: buy before the disclosure event (press release or 8-K) that will bring the contract to broader attention. The disclosure itself often acts as a catalyst.

---

## Why This Works (and When It Doesn't)

**Works when:**
- The company is small enough that no one is systematically watching it
- The contract is material enough to move the needle on revenue
- There's a genuine news silence — the market hasn't seen it yet
- The stock has enough liquidity to trade in and out cleanly

**Doesn't work when:**
- The company is large (Lockheed, Raytheon) — the market already models government revenue into the price
- The contract is a modification or IDIQ ceiling with no obligated money — no actual revenue signal
- The award is for a subsidiary of a conglomerate — the signal drowns in the parent's scale
- The company has already issued a PR or 8-K — the edge is gone

---

## Why v0 Is Local

v0 runs entirely on your laptop with CSVs. No database, no cloud, no infrastructure. This is intentional — it lets you validate the signal quality and build intuition about the pipeline before committing to productionizing it. The bottleneck in v0 is human review of fuzzy matches, not compute.

The natural v1 would add: a proper database (PostgreSQL), automated daily runs via cron, email/Slack alerts on new high-score hits, and potentially a backtesting module to measure how often high-scoring alerts preceded price moves.

---

## Data Sources

| Source | What it provides | Cost |
|---|---|---|
| USASpending.gov | Federal contract awards | Free |
| SAM.gov | Procurement opportunities | Free (API key required) |
| SEC EDGAR | Company tickers, CIK numbers, 8-K filings | Free |
| Polygon.io | Market data (price, volume, spread) | Paid |
| Financial Modeling Prep | Market data (fallback) | Paid |
