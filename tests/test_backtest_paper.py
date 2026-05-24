from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from earlybird.backtest import BacktestConfig, one_row_per_ticker, run_backtest
from earlybird.paper import PaperConfig, run_paper_portfolio


def _scored() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"candidate_uid": "a|AAA", "ticker": "AAA", "signal_score": 45, "award_amount": 10_000_000, "scored_at": "2026-05-12T12:00:00", "company_name": "AAA Inc"},
            {"candidate_uid": "b|AAA", "ticker": "AAA", "signal_score": 30, "award_amount": 90_000_000, "scored_at": "2026-05-12T12:00:00", "company_name": "AAA Inc"},
            {"candidate_uid": "c|BBB", "ticker": "BBB", "signal_score": 35, "award_amount": 20_000_000, "scored_at": "2026-05-12T12:00:00", "company_name": "BBB Inc"},
            {"candidate_uid": "d|CCC", "ticker": "CCC", "signal_score": 20, "award_amount": 50_000_000, "scored_at": "2026-05-12T12:00:00", "company_name": "CCC Inc"},
        ]
    )


def _fetcher(ticker: str, start: date, end: date) -> pd.DataFrame:
    dates = pd.date_range(date(2026, 5, 12), date(2026, 5, 29), freq="B")
    base = {"AAA": 100, "BBB": 50, "CCC": 25, "SPY": 100, "QQQ": 100, "IWM": 100}.get(ticker, 10)
    close = []
    for i, _ in enumerate(dates):
        if ticker == "AAA":
            close.append(base + i)
        elif ticker == "BBB":
            close.append(base - i)
        else:
            close.append(base)
    return pd.DataFrame({"Close": close}, index=dates)


def test_backtest_buys_one_row_per_ticker() -> None:
    unique = one_row_per_ticker(_scored())
    assert len(unique[unique["ticker"] == "AAA"]) == 1
    assert int(unique[unique["ticker"] == "AAA"].iloc[0]["signal_score"]) == 45


def test_backtest_compares_all_cutoffs_and_handles_missing_buys() -> None:
    results, trades, _equity = run_backtest(
        _scored(),
        config=BacktestConfig(cutoffs=[30, 40, 50, 60, 70], hold_days=10, starting_cash=10_000),
        fetcher=_fetcher,
    )
    assert results["cutoff"].tolist() == [30, 40, 50, 60, 70]
    assert int(results[results["cutoff"] == 30].iloc[0]["positions"]) == 2
    assert int(results[results["cutoff"] == 40].iloc[0]["positions"]) == 1
    assert int(results[results["cutoff"] == 70].iloc[0]["positions"]) == 0
    assert len(trades[trades["ticker"] == "AAA"]) == 2  # cutoff 30 and cutoff 40, not duplicate award rows


def test_paper_trader_uses_starting_cash_and_equal_weight() -> None:
    portfolio, trades, _equity = run_paper_portfolio(
        _scored(),
        config=PaperConfig(cash=10_000, cutoff=30, hold_days=10),
        fetcher=_fetcher,
    )
    assert float(portfolio.iloc[0]["starting_cash"]) == 10_000
    assert len(trades) == 2
    assert set(round(float(x), 2) for x in trades["position_cost"]) == {5_000.00}


def test_missing_price_data_does_not_crash() -> None:
    def missing_fetcher(ticker: str, start: date, end: date) -> pd.DataFrame:
        return pd.DataFrame()

    results, trades, _equity = run_backtest(
        _scored(),
        config=BacktestConfig(cutoffs=[30], hold_days=10, starting_cash=10_000),
        fetcher=missing_fetcher,
    )
    assert len(results) == 1
    assert len(trades) == 2
    assert trades["return_pct"].isna().all()


def test_stop_loss_limits_bad_trade() -> None:
    results, trades, _equity = run_backtest(
        _scored(),
        config=BacktestConfig(cutoffs=[30], hold_days=10, starting_cash=10_000, stop_loss_pct=5),
        fetcher=_fetcher,
    )
    bbb = trades[trades["ticker"] == "BBB"].iloc[0]
    assert bbb["exit_reason"] == "stop_loss"
    assert float(bbb["return_pct"]) >= -6.01
    assert float(results.iloc[0]["worst_trade_return_pct"]) >= -6.01
