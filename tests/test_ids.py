from earlybird.ids import award_uid, match_uid, recipient_uid


def test_award_uid() -> None:
    assert award_uid("usaspending", "123") == "usaspending:123"


def test_recipient_uid_stable() -> None:
    a = recipient_uid("ACME")
    b = recipient_uid("ACME")
    assert a == b


def test_match_uid_stable() -> None:
    x = match_uid("usaspending:123", "abcd")
    y = match_uid("usaspending:123", "ABCD")
    assert x == y
