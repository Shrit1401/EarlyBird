from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.paths import paths


def _load_csv(name: str) -> pd.DataFrame:
    p = paths().processed_dir / name
    return read_csv(p)


def _save_csv(name: str, df: pd.DataFrame) -> None:
    p = paths().processed_dir / name
    atomic_write_csv(df, p)


st.set_page_config(page_title="EarlyBird v0", layout="wide")
st.title("EarlyBird v0 (Local)")

tab_watch, tab_feed, tab_matches, tab_review = st.tabs(["Watchlist", "Contract Feed", "Ticker Matches", "Manual Review"])

with tab_watch:
    wl = _load_csv("watchlist.csv")
    scored = _load_csv("scored_candidates.csv")
    st.subheader("Watchlist")
    if wl.empty:
        if scored.empty:
            st.info("No scored candidates yet. Run scripts/score_alerts.py")
        else:
            st.warning("Watchlist is empty at current thresholds. Showing top scored candidates instead.")
            view = scored.sort_values(by=["signal_score"], ascending=False).head(50)
            st.dataframe(view, use_container_width=True, hide_index=True)
    else:
        st.dataframe(wl, use_container_width=True, hide_index=True)

with tab_feed:
    awards = _load_csv("awards.csv")
    st.subheader("Contract Feed")
    if awards.empty:
        st.info("No awards yet. Run scripts/pull_usaspending.py and/or scripts/pull_sam_opportunities.py")
    else:
        min_amt = st.number_input("Min award amount", min_value=0, value=1_000_000, step=100_000)
        view = awards.copy()
        if "award_amount" in view.columns:
            view["award_amount"] = pd.to_numeric(view["award_amount"], errors="coerce")
            view = view[(view["award_amount"].isna()) | (view["award_amount"] >= min_amt)]
        if "last_seen_at" in view.columns:
            view.sort_values(by=["last_seen_at"], ascending=False, inplace=True)
        st.dataframe(view.head(500), use_container_width=True, hide_index=True)

with tab_matches:
    cand = _load_csv("matches_candidates.csv")
    rev = _load_csv("matches_review.csv")
    st.subheader("Ticker Matches")
    if cand.empty:
        st.info("No matches yet. Run scripts/pull_sec_company_tickers.py, scripts/normalize_recipients.py, scripts/match_sec.py")
    else:
        merged = cand.merge(rev[["match_uid", "award_uid", "ticker", "review_status"]], on=["award_uid", "ticker"], how="left")
        merged.sort_values(by=["match_confidence"], ascending=False, inplace=True)
        st.dataframe(merged.head(500), use_container_width=True, hide_index=True)

with tab_review:
    st.subheader("Manual Review")
    rev = _load_csv("matches_review.csv")
    cand = _load_csv("matches_candidates.csv")
    if rev.empty:
        st.info("No review table yet. Run scripts/match_sec.py")
    else:
        # Show only pending by default.
        show = st.selectbox("Show", ["pending", "approved", "rejected", "all"], index=0)
        view = rev.copy()
        if show != "all":
            view = view[view["review_status"] == show]

        # Avoid duplicate column names on merge.
        if "match_confidence" in view.columns:
            view = view.drop(columns=["match_confidence"])
        view = view.merge(
            cand[["award_uid", "ticker", "recipient_name", "company_name", "match_confidence", "evidence"]],
            on=["award_uid", "ticker"],
            how="left",
        )
        if "match_confidence" in view.columns:
            view.sort_values(by=["match_confidence"], ascending=False, inplace=True)

        edited = st.data_editor(
            view,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            column_config={
                "review_status": st.column_config.SelectboxColumn(
                    "review_status", options=["pending", "approved", "rejected"], required=True
                )
            },
            disabled=[
                "match_uid",
                "award_uid",
                "recipient_uid",
                "ticker",
                "match_confidence",
                "recipient_name",
                "company_name",
                "evidence",
            ],
        )
        if st.button("Save decisions"):
            # Persist only the review columns back to matches_review.csv.
            out = rev.copy()
            edited_min = edited[["match_uid", "review_status", "review_notes", "reviewed_at"]].copy()
            # If user changed status, stamp reviewed_at when empty.
            now = pd.Timestamp.utcnow().isoformat()
            edited_min.loc[
                (edited_min["review_status"] != "pending")
                & (edited_min["reviewed_at"].isna() | (edited_min["reviewed_at"].astype(str) == "")),
                "reviewed_at",
            ] = now
            out = out.drop(columns=[c for c in ["review_status", "review_notes", "reviewed_at"] if c in out.columns])
            out = out.merge(edited_min, on=["match_uid"], how="left")
            _save_csv("matches_review.csv", out)
            st.success("Saved matches_review.csv")
