from earlybird.normalize import normalize_org_name


def test_normalize_basic_suffixes_removed() -> None:
    assert normalize_org_name("Acme, Inc.") == "ACME"
    assert normalize_org_name("Acme LLC") == "ACME"


def test_normalize_punctuation_and_whitespace() -> None:
    assert normalize_org_name("  Foo-Bar   Corp ") == "FOO BAR"
