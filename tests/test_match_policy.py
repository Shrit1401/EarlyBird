from earlybird.match_policy import is_common_stock_ticker, should_reject_recipient, shared_distinctive_token


def test_reject_university_recipient() -> None:
    rej, why = should_reject_recipient("UNIVERSITY OF SOUTHERN CALIFORNIA")
    assert rej is True
    assert "UNIVERSITY" in why


def test_common_stock_filters_preferred_and_warrants() -> None:
    ok, _ = is_common_stock_ticker("T")
    assert ok is True

    ok, why = is_common_stock_ticker("T-PA")
    assert ok is False
    assert "preferred" in why

    ok, why = is_common_stock_ticker("DNABW")
    assert ok is False


def test_shared_distinctive_token_blocks_generic() -> None:
    ok, _ = shared_distinctive_token("CAPITAL GROUP", "ARCH CAPITAL GROUP")
    # Only shared tokens are generic, so should be blocked.
    assert ok is False

    ok, _ = shared_distinctive_token("WIDEPOINT INTEGRATED SOLUTIONS", "WIDEPOINT CORP")
    assert ok is True
