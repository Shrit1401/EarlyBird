from __future__ import annotations

import argparse

from earlybird.backtest import DEFAULT_CUTOFFS, run_and_write_backtest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run EarlyBird score-cutoff backtests.")
    parser.add_argument("--cutoffs", default=",".join(str(c) for c in DEFAULT_CUTOFFS))
    parser.add_argument("--hold-days", type=int, default=10)
    parser.add_argument("--cash", type=float, default=10_000.0)
    parser.add_argument("--stop-loss-pct", type=float, default=8.0)
    args = parser.parse_args()

    cutoffs = [int(x) for x in args.cutoffs.split(",") if x.strip()]
    results, trades, _equity = run_and_write_backtest(cutoffs=cutoffs, hold_days=args.hold_days, starting_cash=args.cash, stop_loss_pct=args.stop_loss_pct)
    print(f"wrote {len(results)} backtest result rows and {len(trades)} trade rows")


if __name__ == "__main__":
    main()
