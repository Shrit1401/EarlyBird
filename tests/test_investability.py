from earlybird.investability import compute_investability


def test_investability_rejects_otc() -> None:
    res = compute_investability(
        has_ticker=True,
        match_confidence=100,
        exchange="OTC",
        market_cap=100_000_000,
        share_price=5.0,
        avg_dollar_volume_30d=1_000_000,
        bid_ask_spread=0.02,
        reject_otc=True,
        min_avg_dollar_volume_30d=100_000,
        min_share_price=1.0,
        max_bid_ask_spread=0.05,
        max_market_cap=10_000_000_000,
    )
    assert res.is_tradable is False
    assert res.reject_reason == "otc_rejected"


def test_investability_passes_good_stock() -> None:
    res = compute_investability(
        has_ticker=True,
        match_confidence=100,
        exchange="NASDAQ",
        market_cap=180_000_000,
        share_price=4.2,
        avg_dollar_volume_30d=800_000,
        bid_ask_spread=0.021,
        reject_otc=True,
        min_avg_dollar_volume_30d=100_000,
        min_share_price=1.0,
        max_bid_ask_spread=0.05,
        max_market_cap=10_000_000_000,
    )
    assert res.is_tradable is True
    assert res.investability_score >= 70
