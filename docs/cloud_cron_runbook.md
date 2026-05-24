# EarlyBird Cloud Cron Runbook

This is how to run EarlyBird on a normal cloud computer without Codex automations.

## What To Keep Running

Use two long-running services:

```bash
cd /path/to/project-earlybird
.venv/bin/python -m earlybird.api
```

```bash
cd /path/to/project-earlybird/dashboard
npm run dev
```

Open the dashboard at:

```text
http://YOUR_SERVER_IP:5173
```

If the cloud computer is private, use SSH port forwarding instead:

```bash
ssh -L 5173:127.0.0.1:5173 -L 8787:127.0.0.1:8787 user@YOUR_SERVER_IP
```

Then open:

```text
http://127.0.0.1:5173
```

## What The Scheduled Job Does

The scheduled job runs:

```bash
scripts/run_daily_research.sh
```

That script tries the full pipeline first:

```bash
.venv/bin/python scripts/run_pipeline.py
```

The full pipeline updates contracts, matches companies, scores signals, runs cleanup, runs the backtest, and updates the paper-money account.

If an outside data provider fails, the script still refreshes the dashboard files:

```bash
.venv/bin/python scripts/clean_stale_review_rows.py
.venv/bin/python scripts/run_backtest.py --cutoffs 30,35,40,50,60,70 --hold-days 10 --stop-loss-pct 8
.venv/bin/python scripts/run_paper_trader.py --cash 10000 --cutoff 35 --hold-days 10 --stop-loss-pct 8
```

## Cron Setup

Edit cron:

```bash
crontab -e
```

Run once every hour during the trading day:

```cron
0 9-16 * * 1-5 /path/to/project-earlybird/scripts/run_daily_research.sh
```

Run once per day after market close:

```cron
30 16 * * 1-5 /path/to/project-earlybird/scripts/run_daily_research.sh
```

For a first version, daily after market close is simpler and safer.

## Logs

Logs are written to:

```text
data/logs/
```

Each day gets a file like:

```text
data/logs/earlybird-research-2026-05-23.log
```

## Simple Meaning

Backtest means:

```text
Look backward and ask: if we had bought old signals, would fake money go up?
```

Paper trading means:

```text
Use fake money from now on and track whether the fake account is winning or losing.
```

No real trades are placed.
