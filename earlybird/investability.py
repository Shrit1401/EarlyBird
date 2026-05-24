from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InvestabilityResult:
    is_public: bool
    is_tradable: bool
    investability_score: int
    reject_reason: str | None
    is_otc: bool
    is_penny_stock: bool


def classify_exchange(exchange: str | None) -> tuple[str | None, bool]:
    if not exchange:
        return None, False
    ex = str(exchange).upper().strip()
    # Common values from providers.
    if ex in {"NASDAQ", "NMS", "NAS"}:
        return "NASDAQ", False
    if ex in {"NYSE"}:
        return "NYSE", False
    if ex in {"AMEX", "NYSEAMERICAN", "NYSE AMERICAN"}:
        return "NYSEAMER", False
    if "OTC" in ex or ex in {"PNK", "PINK"}:
        return "OTC", True
    return ex, False


def compute_investability(
    *,
    has_ticker: bool,
    match_confidence: int,
    exchange: str | None,
    market_cap: float | None,
    share_price: float | None,
    avg_dollar_volume_30d: float | None,
    bid_ask_spread: float | None,
    reject_otc: bool,
    min_avg_dollar_volume_30d: float,
    min_share_price: float,
    max_bid_ask_spread: float,
    max_market_cap: float,
) -> InvestabilityResult:
    ex_norm, is_otc = classify_exchange(exchange)
    is_penny = share_price is not None and share_price <= min_share_price

    if not has_ticker:
        return InvestabilityResult(False, False, 0, "no_ticker", is_otc, is_penny)
    if match_confidence < 85:
        return InvestabilityResult(True, False, 0, "match_confidence_low", is_otc, is_penny)
    if reject_otc and is_otc:
        return InvestabilityResult(True, False, 0, "otc_rejected", is_otc, is_penny)
    if share_price is None or share_price <= min_share_price:
        return InvestabilityResult(True, False, 0, "share_price_too_low", is_otc, is_penny)
    if avg_dollar_volume_30d is None or avg_dollar_volume_30d < min_avg_dollar_volume_30d:
        return InvestabilityResult(True, False, 0, "liquidity_too_low", is_otc, is_penny)
    if market_cap is not None and market_cap > max_market_cap:
        return InvestabilityResult(True, False, 0, "market_cap_too_high", is_otc, is_penny)
    if bid_ask_spread is not None and bid_ask_spread >= max_bid_ask_spread:
        return InvestabilityResult(True, False, 0, "spread_too_wide", is_otc, is_penny)

    # Score.
    score = 0

    # Exchange quality (20)
    if ex_norm in {"NASDAQ", "NYSE", "NYSEAMER"}:
        score += 20
    else:
        score += 10

    # Liquidity (25)
    if avg_dollar_volume_30d >= 1_000_000:
        score += 25
    elif avg_dollar_volume_30d >= 500_000:
        score += 20
    elif avg_dollar_volume_30d >= 250_000:
        score += 12
    else:
        score += 8

    # Market cap range (20)
    if market_cap is None:
        score += 8
    elif 50_000_000 <= market_cap <= 500_000_000:
        score += 20
    elif 20_000_000 <= market_cap <= 2_000_000_000:
        score += 16
    elif market_cap < 20_000_000:
        score += 10
    else:
        score += 8

    # Share price / spread (15)
    sp = 0
    if share_price >= 2:
        sp += 8
    elif share_price > 1:
        sp += 5
    if bid_ask_spread is None:
        sp += 4
    elif bid_ask_spread < 0.03:
        sp += 7
    elif bid_ask_spread < 0.05:
        sp += 4
    score += min(sp, 15)

    # Match confidence (20)
    if match_confidence >= 100:
        score += 20
    elif match_confidence >= 90:
        score += 18
    else:
        score += 15

    return InvestabilityResult(True, True, int(score), None, is_otc, is_penny)
