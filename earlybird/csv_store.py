from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd


def read_csv(path: Path, *, dtype: dict | None = None) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype=dtype)


def atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp, index=False)
    tmp.replace(path)


def upsert(df_existing: pd.DataFrame, df_new: pd.DataFrame, *, key_cols: list[str], preserve_cols: list[str] | None = None) -> pd.DataFrame:
    """Upsert df_new into df_existing.

    preserve_cols: columns that should not be overwritten if already set in existing.
    """
    preserve_cols = preserve_cols or []
    if df_existing.empty:
        return df_new.copy()
    if df_new.empty:
        return df_existing.copy()

    existing = df_existing.copy()
    new = df_new.copy()

    for c in key_cols:
        if c not in existing.columns:
            existing[c] = pd.NA
        if c not in new.columns:
            raise ValueError(f"Missing key col {c} in new df")

    # Deduplicate before indexing to prevent "duplicate labels" errors.
    existing = existing.drop_duplicates(subset=key_cols, keep="last")
    new = new.drop_duplicates(subset=key_cols, keep="last")

    existing.set_index(key_cols, inplace=True, drop=False)
    new.set_index(key_cols, inplace=True, drop=False)

    # Ensure all columns exist.
    for c in new.columns:
        if c not in existing.columns:
            existing[c] = pd.NA
        # CSV-backed pipelines often mix numeric + NA + strings over time.
        # Use object dtype to avoid pandas lossy setitem errors during assignment.
        try:
            existing[c] = existing[c].astype("object")
        except Exception:
            # If conversion fails, keep original dtype.
            pass

    # Update existing rows.
    intersect = existing.index.intersection(new.index)
    if len(intersect) > 0:
        for c in new.columns:
            # Keep assignment robust across dtype mismatches.
            try:
                new_col = new.loc[intersect, c].astype("object")
            except Exception:
                new_col = new.loc[intersect, c]
            if c in preserve_cols:
                # Only fill if existing is null/empty.
                existing.loc[intersect, c] = existing.loc[intersect, c].where(
                    existing.loc[intersect, c].notna() & (existing.loc[intersect, c].astype(str) != ""),
                    new_col,
                )
            else:
                existing.loc[intersect, c] = new_col

    # Append new rows.
    missing = new.index.difference(existing.index)
    if len(missing) > 0:
        existing = pd.concat([existing, new.loc[missing]], axis=0)

    existing.reset_index(drop=True, inplace=True)
    return existing


def ensure_columns(df: pd.DataFrame, cols: Iterable[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        if c not in out.columns:
            out[c] = pd.NA
    return out
