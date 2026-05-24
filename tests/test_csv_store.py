import pandas as pd

from earlybird.csv_store import upsert


def test_upsert_handles_dtype_mismatch() -> None:
    # Existing CSVs often infer numeric dtype, then later runs bring in strings/NA.
    existing = pd.DataFrame(
        [
            {"k": "a", "x": 1.0, "first_seen_at": "t0"},
        ]
    )
    new = pd.DataFrame(
        [
            {"k": "a", "x": pd.NA, "first_seen_at": "t1"},
            {"k": "b", "x": "2", "first_seen_at": "t2"},
        ]
    )
    merged = upsert(existing, new, key_cols=["k"], preserve_cols=["first_seen_at"])
    # Preserve first_seen_at for existing key.
    row_a = merged[merged["k"] == "a"].iloc[0]
    assert row_a["first_seen_at"] == "t0"
    # New key is added.
    assert (merged["k"] == "b").any()
