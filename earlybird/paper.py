from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable

import pandas as pd

from .backtest import BacktestConfig, one_row_per_ticker, price_history, run_backtest
from .csv_store import atomic_write_csv, read_csv
from .paths import paths


@dataclass(frozen=True)
class PaperConfig:
    cash: float = 10_000.0
    cutoff: int = 35
    hold_days: int = 10
    stop_loss_pct: float = 8.0


def run_paper_portfolio(
    scored: pd.DataFrame,
    *,
    config: PaperConfig,
    fetcher: Callable[[str, date, date], pd.DataFrame] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    results, trades, equity = run_backtest(
        scored,
        config=BacktestConfig(cutoffs=[config.cutoff], hold_days=config.hold_days, starting_cash=config.cash, stop_loss_pct=config.stop_loss_pct),
        fetcher=fetcher,
    )
    unique = one_row_per_ticker(scored)
    picks = unique[unique["signal_score"] >= config.cutoff].copy() if not unique.empty else pd.DataFrame()
    trade_rows = trades.copy()
    if not trade_rows.empty:
        trade_rows["status"] = trade_rows["is_complete"].map(lambda x: "closed" if bool(x) else "open")
        trade_rows["market_value"] = trade_rows.apply(
            lambda r: (float(r["shares"]) * float(r["exit_price"])) if pd.notna(r.get("shares")) and pd.notna(r.get("exit_price")) else None,
            axis=1,
        )
    else:
        trade_rows = pd.DataFrame(
            columns=[
                "run_date",
                "cutoff",
                "ticker",
                "entry_date",
                "entry_price",
                "exit_date",
                "exit_price",
                "shares",
                "position_cost",
                "pnl",
                "return_pct",
                "status",
                "market_value",
            ]
        )

    portfolio = pd.DataFrame(
        [
            {
                "asof_date": date.today().isoformat(),
                "starting_cash": config.cash,
                "cash": config.cash if picks.empty else 0.0,
                "portfolio_value": float(equity.iloc[0]["portfolio_value"]) if not equity.empty else config.cash,
                "total_pnl": float(results.iloc[0]["total_pnl"]) if not results.empty else 0.0,
                "total_return_pct": float(results.iloc[0]["total_return_pct"]) if not results.empty else 0.0,
                "open_positions": int((trade_rows.get("status") == "open").sum()) if not trade_rows.empty else 0,
                "closed_positions": int((trade_rows.get("status") == "closed").sum()) if not trade_rows.empty else 0,
                "cutoff": config.cutoff,
                "hold_days": config.hold_days,
                "stop_loss_pct": config.stop_loss_pct,
                "note": "Paper money only. Not real trading.",
            }
        ]
    )
    return portfolio, trade_rows, equity


def run_and_write_paper(*, cash: float = 10_000.0, cutoff: int = 35, hold_days: int = 10, stop_loss_pct: float = 8.0) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    p = paths()
    scored = read_csv(p.processed_dir / "scored_candidates.csv")
    portfolio, trades, equity = run_paper_portfolio(scored, config=PaperConfig(cash=cash, cutoff=cutoff, hold_days=hold_days, stop_loss_pct=stop_loss_pct))
    atomic_write_csv(portfolio, p.processed_dir / "paper_portfolio.csv")
    atomic_write_csv(trades, p.processed_dir / "paper_trades.csv")
    atomic_write_csv(equity, p.processed_dir / "paper_equity_curve.csv")
    return portfolio, trades, equity
