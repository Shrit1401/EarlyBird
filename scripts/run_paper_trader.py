from __future__ import annotations

import argparse

from earlybird.paper import run_and_write_paper


def main() -> None:
    parser = argparse.ArgumentParser(description="Run EarlyBird fake-money portfolio.")
    parser.add_argument("--cash", type=float, default=10_000.0)
    parser.add_argument("--cutoff", type=int, default=35)
    parser.add_argument("--hold-days", type=int, default=10)
    parser.add_argument("--stop-loss-pct", type=float, default=8.0)
    args = parser.parse_args()

    portfolio, trades, _equity = run_and_write_paper(cash=args.cash, cutoff=args.cutoff, hold_days=args.hold_days, stop_loss_pct=args.stop_loss_pct)
    value = float(portfolio.iloc[0]["portfolio_value"]) if not portfolio.empty else args.cash
    print(f"paper portfolio value: ${value:,.2f}; wrote {len(trades)} trade rows")


if __name__ == "__main__":
    main()
