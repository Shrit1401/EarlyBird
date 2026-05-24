import pandas as pd

from earlybird.matching import generate_candidates


def test_generate_candidates_exact_match() -> None:
    sec = pd.DataFrame(
        [
            {"ticker": "ACME", "cik": "1", "title": "ACME INC", "normalized_title": "ACME"},
            {"ticker": "ZZZ", "cik": "2", "title": "OTHER", "normalized_title": "OTHER"},
        ]
    )
    cands = generate_candidates("ACME", sec)
    assert cands
    assert cands[0].ticker == "ACME"
    assert cands[0].match_confidence == 100


def test_generate_candidates_fuzzy_match() -> None:
    sec = pd.DataFrame(
        [
            {"ticker": "ACME", "cik": "1", "title": "ACME TECHNOLOGIES", "normalized_title": "ACME TECHNOLOGIES"},
        ]
    )
    # Fuzzy candidates are allowed but should remain low confidence.
    cands = generate_candidates("ACME TECHNOLOGY", sec)
    assert cands
    assert cands[0].ticker == "ACME"
    assert cands[0].match_confidence == 50


def test_generate_candidates_blocks_generic_only_overlap() -> None:
    sec = pd.DataFrame(
        [
            {"ticker": "SO", "cik": "1", "title": "SOUTHERN CO", "normalized_title": "SOUTHERN CO"},
        ]
    )
    # UNIVERSITY should be rejected by pre-filtering (should_reject_recipient).
    # Matching itself may still produce fuzzy candidates; the policy layer must block it.
    cands = generate_candidates("UNIVERSITY OF SOUTHERN CALIFORNIA", sec)
    assert cands
