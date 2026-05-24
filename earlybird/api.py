from __future__ import annotations

import json
import math
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pandas as pd

from .backtest import DEFAULT_CUTOFFS, run_and_write_backtest
from .csv_store import read_csv
from .paper import run_and_write_paper
from .paths import paths


def _records(df: pd.DataFrame, limit: int | None = None) -> list[dict[str, object]]:
    if df.empty:
        return []
    clean = df.where(pd.notna(df), None)
    if limit is not None:
        clean = clean.head(limit)
    return clean.to_dict(orient="records")


def _json_clean(value: object) -> object:
    if isinstance(value, dict):
        return {k: _json_clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_clean(v) for v in value]
    if isinstance(value, tuple):
        return [_json_clean(v) for v in value]
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    return value


def _read(name: str) -> pd.DataFrame:
    return read_csv(paths().processed_dir / name)


def summary_payload() -> dict[str, object]:
    backtest = _read("backtest_results.csv")
    paper = _read("paper_portfolio.csv")
    scored = _read("scored_candidates.csv")
    health = data_health_payload()
    best = {}
    if not backtest.empty:
        best_row = backtest.sort_values(by=["total_return_pct"], ascending=False).iloc[0]
        best = best_row.where(pd.notna(best_row), None).to_dict()
    return {
        "best_backtest": best,
        "paper": _records(paper, 1)[0] if not paper.empty else {},
        "signal_count": int(len(scored)),
        "unique_tickers": int(scored["ticker"].nunique()) if "ticker" in scored.columns and not scored.empty else 0,
        "data_health": health["summary"],
    }


def data_health_payload() -> dict[str, object]:
    cand = _read("matches_candidates.csv")
    rev = _read("matches_review.csv")
    scored = _read("scored_candidates.csv")
    market = _read("market_snapshots.csv")
    stale_review = 0
    archived_stale = len(_read("matches_review_stale_archive.csv"))
    if not cand.empty and not rev.empty:
        current = set(map(tuple, cand[["award_uid", "ticker"]].astype(str).to_numpy()))
        stale_review = sum(tuple(x) not in current for x in rev[["award_uid", "ticker"]].astype(str).to_numpy())
    missing_prices = 0
    if not scored.empty:
        missing_prices = int(scored.get("share_price", pd.Series(dtype=float)).isna().sum())
    warnings = []
    if stale_review:
        warnings.append(f"{stale_review} old review rows do not match the current candidate list.")
    if missing_prices:
        warnings.append(f"{missing_prices} scored rows are missing prices.")
    if market.empty:
        warnings.append("No market snapshot file found.")
    return {
        "summary": {
            "stale_review_rows": int(stale_review),
            "archived_stale_review_rows": int(archived_stale),
            "missing_prices": int(missing_prices),
            "current_candidates": int(len(cand)),
            "scored_rows": int(len(scored)),
            "market_rows": int(len(market)),
        },
        "warnings": warnings,
    }


class EarlyBirdHandler(BaseHTTPRequestHandler):
    def _send(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(_json_clean(payload), allow_nan=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self._send({})

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/summary":
            self._send(summary_payload())
        elif path == "/api/backtest":
            self._send({"results": _records(_read("backtest_results.csv")), "equity": _records(_read("backtest_equity_curve.csv"))})
        elif path == "/api/backtest/trades":
            self._send({"trades": _records(_read("backtest_trades.csv"))})
        elif path == "/api/paper":
            self._send(
                {
                    "portfolio": _records(_read("paper_portfolio.csv")),
                    "trades": _records(_read("paper_trades.csv")),
                    "equity": _records(_read("paper_equity_curve.csv")),
                }
            )
        elif path == "/api/signals":
            self._send({"signals": _records(_read("scored_candidates.csv"))})
        elif path == "/api/data-health":
            self._send(data_health_payload())
        else:
            self._send({"error": "not_found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/api/backtest/run":
            cutoffs = [int(x) for x in (qs.get("cutoffs", ["30,40,50,60,70"])[0]).split(",") if x.strip()]
            hold_days = int(qs.get("hold_days", ["10"])[0])
            stop_loss_pct = float(qs.get("stop_loss_pct", ["8"])[0])
            results, trades, equity = run_and_write_backtest(cutoffs=cutoffs or DEFAULT_CUTOFFS, hold_days=hold_days, stop_loss_pct=stop_loss_pct)
            self._send({"results": _records(results), "trades": _records(trades), "equity": _records(equity)})
        elif parsed.path == "/api/paper/run":
            cash = float(qs.get("cash", ["10000"])[0])
            cutoff = int(qs.get("cutoff", ["35"])[0])
            hold_days = int(qs.get("hold_days", ["10"])[0])
            stop_loss_pct = float(qs.get("stop_loss_pct", ["8"])[0])
            portfolio, trades, equity = run_and_write_paper(cash=cash, cutoff=cutoff, hold_days=hold_days, stop_loss_pct=stop_loss_pct)
            self._send({"portfolio": _records(portfolio), "trades": _records(trades), "equity": _records(equity)})
        else:
            self._send({"error": "not_found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8787), EarlyBirdHandler)
    print("EarlyBird API running at http://127.0.0.1:8787")
    server.serve_forever()


if __name__ == "__main__":
    main()
