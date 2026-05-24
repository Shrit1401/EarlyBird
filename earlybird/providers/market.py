from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import pandas as pd

import yfinance as yf

from ..http import Http


@dataclass(frozen=True)
class MarketSnapshot:
    ticker: str
    asof_date: str
    price: float | None
    market_cap: float | None
    avg_volume_30d: float | None
    avg_dollar_volume_30d: float | None
    exchange: str | None
    bid: float | None
    ask: float | None
    bid_ask_spread: float | None
    provider: str
    asof_ts: str


def _safe_float(x: Any) -> float | None:
    try:
        if x is None:
            return None
        v = float(x)
        if pd.isna(v):
            return None
        return v
    except Exception:
        return None


def fetch_yahoo_snapshot(ticker: str) -> dict[str, Any]:
    t = yf.Ticker(ticker)
    info = t.fast_info
    # fast_info is not always complete; fallback to .info may be rate-limited.
    out: dict[str, Any] = {
        "ticker": ticker.upper(),
        "price": _safe_float(getattr(info, "last_price", None) if hasattr(info, "last_price") else info.get("lastPrice")),
        "market_cap": _safe_float(info.get("marketCap")),
        "avg_volume_30d": _safe_float(info.get("tenDayAverageVolume")) or _safe_float(info.get("threeMonthAverageVolume")),
        "exchange": info.get("exchange"),
    }
    price = out.get("price")
    vol = out.get("avg_volume_30d")
    if price is not None and vol is not None:
        out["avg_dollar_volume_30d"] = float(price) * float(vol)
    else:
        out["avg_dollar_volume_30d"] = None
    out["bid"] = None
    out["ask"] = None
    out["bid_ask_spread"] = None
    out["provider"] = "yahoo"
    out["asof_date"] = date.today().isoformat()
    return out


def fetch_polygon_snapshot(http: Http, ticker: str, api_key: str) -> dict[str, Any] | None:
    if not api_key:
        return None
    # Price + market cap are spread across endpoints depending on plan.
    # v0: use a simple quote endpoint for bid/ask and previous close for price.
    tk = ticker.upper()
    quote_url = f"https://api.polygon.io/v3/quotes/{tk}"
    q = http.get(quote_url, params={"apiKey": api_key, "limit": 1}).json()
    results = (q.get("results") or [])
    bid = ask = None
    if results:
        bid = results[0].get("bid_price")
        ask = results[0].get("ask_price")
    prev_url = f"https://api.polygon.io/v2/aggs/ticker/{tk}/prev"
    prev = http.get(prev_url, params={"apiKey": api_key}).json()
    prev_results = (prev.get("results") or [])
    price = prev_results[0].get("c") if prev_results else None

    snap: dict[str, Any] = {
        "ticker": tk,
        "price": _safe_float(price),
        "market_cap": None,
        "avg_volume_30d": None,
        "avg_dollar_volume_30d": None,
        "exchange": None,
        "bid": _safe_float(bid),
        "ask": _safe_float(ask),
        "bid_ask_spread": None,
        "provider": "polygon",
        "asof_date": date.today().isoformat(),
    }
    if snap["bid"] is not None and snap["ask"] is not None:
        mid = (snap["bid"] + snap["ask"]) / 2.0
        if mid > 0:
            snap["bid_ask_spread"] = (snap["ask"] - snap["bid"]) / mid
    return snap


def fetch_fmp_snapshot(http: Http, ticker: str, api_key: str) -> dict[str, Any] | None:
    if not api_key:
        return None
    tk = ticker.upper()
    # Profile provides market cap and price; exchangeShortName provides exchange-ish.
    url = f"https://financialmodelingprep.com/api/v3/profile/{tk}"
    data = http.get(url, params={"apikey": api_key}).json()
    if not data:
        return None
    r = data[0]
    snap: dict[str, Any] = {
        "ticker": tk,
        "price": _safe_float(r.get("price")),
        "market_cap": _safe_float(r.get("mktCap")),
        "avg_volume_30d": _safe_float(r.get("volAvg")),
        "exchange": r.get("exchangeShortName") or r.get("exchange"),
        "bid": None,
        "ask": None,
        "bid_ask_spread": None,
        "provider": "fmp",
        "asof_date": date.today().isoformat(),
    }
    if snap["price"] is not None and snap["avg_volume_30d"] is not None:
        snap["avg_dollar_volume_30d"] = float(snap["price"]) * float(snap["avg_volume_30d"])
    else:
        snap["avg_dollar_volume_30d"] = None
    return snap


def best_effort_snapshot(http: Http, ticker: str, *, polygon_key: str | None, fmp_key: str | None) -> dict[str, Any]:
    # Deterministic precedence: polygon -> fmp -> yahoo.
    snap = fetch_polygon_snapshot(http, ticker, polygon_key or "")
    if snap is None:
        snap = fetch_fmp_snapshot(http, ticker, fmp_key or "")
    if snap is None:
        snap = fetch_yahoo_snapshot(ticker)
    # Enrich derived.
    price = snap.get("price")
    vol = snap.get("avg_volume_30d")
    if snap.get("avg_dollar_volume_30d") is None and price is not None and vol is not None:
        snap["avg_dollar_volume_30d"] = float(price) * float(vol)
    return snap
