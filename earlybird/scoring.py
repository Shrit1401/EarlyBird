from __future__ import annotations

def materiality_points(award_to_market_cap: float | None) -> int:
    if award_to_market_cap is None:
        return 0
    x = award_to_market_cap
    if x > 0.30:
        return 40
    if x > 0.20:
        return 32
    if x > 0.10:
        return 24
    if x > 0.05:
        return 16
    if x > 0.02:
        return 8
    return 0


def obscurity_points(market_cap: float | None) -> int:
    if market_cap is None:
        return 4
    if market_cap < 100_000_000:
        return 15
    if market_cap < 300_000_000:
        return 12
    if market_cap < 1_000_000_000:
        return 8
    if market_cap < 2_000_000_000:
        return 4
    return 0


def tradability_points(avg_dollar_volume_30d: float | None) -> int:
    if avg_dollar_volume_30d is None:
        return 0
    if avg_dollar_volume_30d > 1_000_000:
        return 10
    if avg_dollar_volume_30d > 500_000:
        return 8
    if avg_dollar_volume_30d > 100_000:
        return 5
    return 0
