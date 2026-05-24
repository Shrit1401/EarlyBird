import pandas as pd

from earlybird.match_policy import should_reject_recipient
from earlybird.matching import generate_candidates


def _sec_row(ticker: str, name: str) -> dict:
    return {"ticker": ticker, "cik": "1", "title": name, "normalized_title": name}


def test_negative_uscsouthern() -> None:
    rej, _ = should_reject_recipient("UNIVERSITY OF SOUTHERN CALIFORNIA")
    assert rej is True


def test_negative_capital_group_does_not_match_capital_names() -> None:
    sec = pd.DataFrame(
        [
            _sec_row("ACGL", "ARCH CAPITAL GROUP"),
            _sec_row("KNSL", "KINSALE CAPITAL GROUP"),
            _sec_row("ECPG", "ENCORE CAPITAL GROUP"),
        ]
    )
    cands = generate_candidates("CAPITAL GROUP", sec)
    assert cands == []


def test_negative_joint_venture_blocked_by_policy() -> None:
    rej, why = should_reject_recipient("DDD DVG JOINT VENTURE")
    assert rej is True
    assert "joint_venture" in why


def test_negative_armada_ltd_not_auto_matched_to_acquisition() -> None:
    # This isn't a recipient reject; it should be handled by security filtering and distinctive-token logic.
    sec = pd.DataFrame([_sec_row("AACI", "ARMADA ACQUISITION CORP")])
    cands = generate_candidates("ARMADA LTD", sec)
    # Allowed as fuzzy candidate, but must remain low confidence.
    assert not any(c.match_confidence >= 90 for c in cands)


def test_positive_geo_group_exact_like() -> None:
    sec = pd.DataFrame([_sec_row("GEO", "GEO GROUP")])
    cands = generate_candidates("THE GEO GROUP", sec)
    assert cands
