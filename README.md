# EarlyBird Trading Lab

EarlyBird is a local research app for testing whether government-contract signals
could have helped a fake-money trading account.

It is research software only:

- No real orders are placed.
- The paper account uses fake money.
- Python handles data pulls, scoring, backtests, and paper trading.
- The React dashboard shows the results in simple English.

## Setup

Create the Python environment:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e .
```

Create local config:

```bash
cp config/example.local.yaml config/local.yaml
```

Edit `config/local.yaml`:
- Set a real `http.user_agent` (SEC expects this)
- Optional: set `sam.api_key`, `market_data.polygon_api_key`, `market_data.fmp_api_key`

Install the dashboard:

```bash
cd dashboard
npm install
cd ..
```

## Run The App

Start the local Python API:

```bash
.venv/bin/python -m earlybird.api
```

In another terminal, start the React dashboard:

```bash
cd dashboard
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

## Daily Research Run

Run the full pipeline:

```bash
.venv/bin/python scripts/run_pipeline.py
```

Or use the cloud/cron guide:

```text
docs/cloud_cron_runbook.md
```

## Backtest And Paper Trading

Backtest score cutoffs:

```bash
.venv/bin/python scripts/run_backtest.py --cutoffs 30,35,40,50,60,70 --hold-days 10 --stop-loss 8
```

Run fake-money paper trading:

```bash
.venv/bin/python scripts/run_paper_trader.py --cash 10000 --cutoff 35 --hold-days 10 --stop-loss 8
```

## Current Dashboard Sections

- Dashboard: fake account value, trade stats, and easy graphs.
- Analytics: score cutoff results and benchmark comparisons.
- Paper Trades: current fake buys, fake profit/loss, and stop-loss behavior.
- Signals: current candidates with one row per ticker.
- Health: stale review rows, missing prices, and data warnings.
- Learn: plain-English explanation of what can work and what can fail.

## Legacy Streamlit App

The old Streamlit app is still available:

```bash
.venv/bin/streamlit run earlybird/dashboard/app.py
```

## Outputs

- `data/processed/awards.csv`
- `data/processed/recipients.csv`
- `data/processed/sec_companies.csv`
- `data/processed/matches_candidates.csv`
- `data/processed/matches_review.csv` (your manual decisions)
- `data/processed/market_snapshots.csv`
- `data/processed/investability_checks.csv`
- `data/processed/news_checks.csv`
- `data/processed/scored_candidates.csv`
- `data/processed/watchlist.csv`
- `data/processed/backtest_results.csv`
- `data/processed/backtest_trades.csv`
- `data/processed/paper_portfolio.csv`
- `data/processed/paper_trades.csv`
- `data/processed/paper_equity_curve.csv`
