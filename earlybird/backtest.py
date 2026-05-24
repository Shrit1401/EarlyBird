from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Callable, Iterable

import pandas as pd
import yfinance as yf

from .csv_store import atomic_write_csv, read_csv
from .paths import paths


DEFAULT_CUTOFFS = [30, 40, 50, 60, 70]
DEFAULT_BENCHMARKS = ["SPY", "QQQ", "IWM"]


@dataclass(frozen=True)
class BacktestConfig:
    cutoffs: list[int]
    hold_days: int = 10
    starting_cash: float = 10_000.0
    stop_loss_pct: float = 8.0
    benchmarks: list[str] | None = None


def _safe_float(value: object) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


def infer_run_date(scored: pd.DataFrame) -> date:
    if scored.empty:
        return date.today()
    for col in ["signal_date", "market_asof_date", "scored_at"]:
        if col not in scored.columns:
            continue
        parsed = pd.to_datetime(scored[col], errors="coerce").dropna()
        if not parsed.empty:
            return parsed.min().date()
    return date.today()


def one_row_per_ticker(scored: pd.DataFrame) -> pd.DataFrame:
    if scored.empty:
        return scored.copy()
    out = scored.copy()
    out["signal_score"] = pd.to_numeric(out.get("signal_score"), errors="coerce").fillna(0)
    out["award_amount"] = pd.to_numeric(out.get("award_amount"), errors="coerce").fillna(0)
    out.sort_values(by=["signal_score", "award_amount"], ascending=[False, False], inplace=True)
    return out.drop_duplicates(subset=["ticker"], keep="first").reset_index(drop=True)


def price_history(
    tickers: Iterable[str],
    start: date,
    end: date,
    *,
    fetcher: Callable[[str, date, date], pd.DataFrame] | None = None,
) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    for ticker in sorted({str(t).upper() for t in tickers if str(t).strip()}):
        if fetcher is not None:
            hist = fetcher(ticker, start, end)
        else:
            hist = yf.Ticker(ticker).history(start=start.isoformat(), end=(end + timedelta(days=1)).isoformat(), auto_adjust=False)
        if hist is None or hist.empty:
            out[ticker] = pd.DataFrame()
            continue
        hist = hist.copy()
        hist.index = pd.to_datetime(hist.index).tz_localize(None)
        out[ticker] = hist
    return out


def _entry_exit(
    hist: pd.DataFrame,
    run_date: date,
    hold_days: int,
    *,
    stop_loss_pct: float | None = None,
) -> tuple[date | None, float | None, date | None, float | None, bool, str]:
    if hist.empty or "Close" not in hist.columns:
        return None, None, None, None, False, "missing_price"
    h = hist[pd.to_datetime(hist.index).date >= run_date].copy()
    if h.empty:
        return None, None, None, None, False, "missing_price"
    entry_idx = h.index[0]
    exit_pos = min(hold_days, len(h) - 1)
    entry_price = float(h.iloc[0]["Close"])
    if stop_loss_pct is not None and stop_loss_pct > 0 and entry_price > 0:
        stop_price = entry_price * (1 - stop_loss_pct / 100)
        for idx, row in h.iloc[1 : exit_pos + 1].iterrows():
            close = float(row["Close"])
            if close <= stop_price:
                complete = len(h) > hold_days
                return entry_idx.date(), entry_price, idx.date(), close, complete, "stop_loss"
    exit_idx = h.index[exit_pos]
    complete = len(h) > hold_days
    return entry_idx.date(), entry_price, exit_idx.date(), float(h.iloc[exit_pos]["Close"]), complete, "time_exit"


def _max_drawdown(values: list[float]) -> float:
    peak = None
    worst = 0.0
    for value in values:
        peak = value if peak is None else max(peak, value)
        if peak and peak > 0:
            worst = min(worst, (value / peak) - 1.0)
    return worst


def run_backtest(
    scored: pd.DataFrame,
    *,
    config: BacktestConfig,
    fetcher: Callable[[str, date, date], pd.DataFrame] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if scored.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    run_date = infer_run_date(scored)
    unique = one_row_per_ticker(scored)
    tickers = unique["ticker"].dropna().astype(str).str.upper().tolist()
    benchmarks = config.benchmarks or DEFAULT_BENCHMARKS
    end = date.today()
    histories = price_history(tickers + benchmarks, run_date - timedelta(days=3), end, fetcher=fetcher)

    trades: list[dict[str, object]] = []
    equity_rows: list[dict[str, object]] = []
    results: list[dict[str, object]] = []

    for cutoff in config.cutoffs:
        picks = unique[unique["signal_score"] >= cutoff].copy()
        picks = picks[picks["ticker"].fillna("").astype(str) != ""]
        position_count = len(picks)
        per_position = config.starting_cash / position_count if position_count else 0.0
        values = [config.starting_cash]

        for _, pick in picks.iterrows():
            ticker = str(pick["ticker"]).upper()
            entry_date, entry_price, exit_date, exit_price, complete, exit_reason = _entry_exit(
                histories.get(ticker, pd.DataFrame()),
                run_date,
                config.hold_days,
                stop_loss_pct=config.stop_loss_pct,
            )
            if entry_price is None or exit_price is None or entry_price <= 0:
                ret = None
                pnl = None
                shares = None
            else:
                shares = per_position / entry_price
                pnl = shares * (exit_price - entry_price)
                ret = (exit_price / entry_price) - 1.0
                values.append(values[-1] + float(pnl))
            trades.append(
                {
                    "run_date": run_date.isoformat(),
                    "cutoff": cutoff,
                    "ticker": ticker,
                    "candidate_uid": pick.get("candidate_uid"),
                    "signal_score": int(pick.get("signal_score") or 0),
                    "company_name": pick.get("company_name"),
                    "entry_date": entry_date.isoformat() if entry_date else "",
                    "entry_price": entry_price,
                    "exit_date": exit_date.isoformat() if exit_date else "",
                    "exit_price": exit_price,
                    "hold_days_requested": config.hold_days,
                    "stop_loss_pct": config.stop_loss_pct,
                    "exit_reason": exit_reason,
                    "is_complete": complete,
                    "shares": shares,
                    "position_cost": per_position if shares is not None else None,
                    "pnl": pnl,
                    "return_pct": None if ret is None else ret * 100,
                    "plain_reason": pick.get("reasons") or "",
                }
            )

        cutoff_trades = [t for t in trades if t["cutoff"] == cutoff]
        closed_returns = [float(t["return_pct"]) for t in cutoff_trades if t["return_pct"] is not None]
        total_pnl = sum(float(t["pnl"]) for t in cutoff_trades if t["pnl"] is not None)
        final_value = config.starting_cash + total_pnl

        bench_returns: dict[str, float | None] = {}
        for bench in benchmarks:
            _ed, ep, _xd, xp, _complete, _reason = _entry_exit(histories.get(bench, pd.DataFrame()), run_date, config.hold_days, stop_loss_pct=None)
            bench_returns[f"{bench.lower()}_return_pct"] = None if ep is None or xp is None else ((xp / ep) - 1.0) * 100

        results.append(
            {
                "run_date": run_date.isoformat(),
                "cutoff": cutoff,
                "starting_cash": config.starting_cash,
                "final_value": final_value,
                "total_return_pct": ((final_value / config.starting_cash) - 1.0) * 100 if config.starting_cash else 0,
                "total_pnl": total_pnl,
                "positions": position_count,
                "stop_loss_pct": config.stop_loss_pct,
                "win_rate_pct": (sum(1 for r in closed_returns if r > 0) / len(closed_returns) * 100) if closed_returns else 0,
                "avg_trade_return_pct": sum(closed_returns) / len(closed_returns) if closed_returns else 0,
                "best_trade_return_pct": max(closed_returns) if closed_returns else 0,
                "worst_trade_return_pct": min(closed_returns) if closed_returns else 0,
                "max_drawdown_pct": _max_drawdown(values) * 100,
                **bench_returns,
            }
        )
        equity_rows.append(
            {
                "run_date": run_date.isoformat(),
                "cutoff": cutoff,
                "asof_date": date.today().isoformat(),
                "portfolio_value": final_value,
                "cash": 0 if position_count else config.starting_cash,
                "note": "latest available close; incomplete if 10 trading days have not elapsed",
            }
        )

    return pd.DataFrame(results), pd.DataFrame(trades), pd.DataFrame(equity_rows)


def run_and_write_backtest(*, cutoffs: list[int] | None = None, hold_days: int = 10, starting_cash: float = 10_000.0, stop_loss_pct: float = 8.0) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    p = paths()
    scored = read_csv(p.processed_dir / "scored_candidates.csv")
    results, trades, equity = run_backtest(
        scored,
        config=BacktestConfig(cutoffs=cutoffs or DEFAULT_CUTOFFS, hold_days=hold_days, starting_cash=starting_cash, stop_loss_pct=stop_loss_pct),
    )
    atomic_write_csv(results, p.processed_dir / "backtest_results.csv")
    atomic_write_csv(trades, p.processed_dir / "backtest_trades.csv")
    atomic_write_csv(equity, p.processed_dir / "backtest_equity_curve.csv")

    snapshots = scored.copy()
    if not snapshots.empty:
        snapshots["snapshot_recorded_at"] = datetime.utcnow().isoformat()
    atomic_write_csv(snapshots, p.processed_dir / "run_snapshots.csv")
    return results, trades, equity
