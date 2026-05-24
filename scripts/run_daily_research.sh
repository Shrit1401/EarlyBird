#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

LOG_DIR="data/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/earlybird-research-$(date +%Y-%m-%d).log"

{
  echo "=== EarlyBird research run started at $(date -u +"%Y-%m-%dT%H:%M:%SZ") ==="

  if .venv/bin/python scripts/run_pipeline.py; then
    echo "full pipeline completed"
  else
    echo "full pipeline failed; running dashboard refresh fallback"
    .venv/bin/python scripts/clean_stale_review_rows.py
    .venv/bin/python scripts/run_backtest.py --cutoffs 30,35,40,50,60,70 --hold-days 10 --stop-loss-pct 8
    .venv/bin/python scripts/run_paper_trader.py --cash 10000 --cutoff 35 --hold-days 10 --stop-loss-pct 8
  fi

  echo "=== EarlyBird research run finished at $(date -u +"%Y-%m-%dT%H:%M:%SZ") ==="
} 2>&1 | tee -a "$LOG_FILE"
