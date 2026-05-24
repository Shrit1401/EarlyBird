from __future__ import annotations

import pandas as pd


def test_stale_review_count_logic() -> None:
    candidates = pd.DataFrame([{"award_uid": "a", "ticker": "AAA"}, {"award_uid": "b", "ticker": "BBB"}])
    review = pd.DataFrame([{"award_uid": "a", "ticker": "AAA"}, {"award_uid": "old", "ticker": "ZZZ"}])
    current = set(map(tuple, candidates[["award_uid", "ticker"]].astype(str).to_numpy()))
    stale = sum(tuple(x) not in current for x in review[["award_uid", "ticker"]].astype(str).to_numpy())
    assert stale == 1
