from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.config import load_config
from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.contract_quality import classify_contract_quality
from earlybird.paths import paths
from earlybird.scoring import materiality_points, obscurity_points, tradability_points


def main() -> None:
    cfg = load_config()
    p = paths()

    awards = read_csv(p.processed_dir / "awards.csv")
    review = read_csv(p.processed_dir / "matches_review.csv")
    cand = read_csv(p.processed_dir / "matches_candidates.csv")
    market = read_csv(p.processed_dir / "market_snapshots.csv")
    inv = read_csv(p.processed_dir / "investability_checks.csv")
    news = read_csv(p.processed_dir / "news_checks.csv")

    if any(df.empty for df in [awards, review, cand, market, inv]):
        print("missing required inputs (awards, matches, market, investability)")
        return

    approved = review[review["review_status"] == "approved"].copy()
    # Only score approvals that still exist in the current candidate set.
    # This prevents old manual approvals from previous runs leaking into today's signals.
    base = approved.merge(cand, on=["award_uid", "recipient_uid", "ticker"], how="inner")
    base = base.merge(awards, on=["award_uid"], how="left", suffixes=("", "_award"))

    market_latest = market.drop_duplicates(subset=["ticker"], keep="last")
    base = base.merge(market_latest, on=["ticker"], how="left", suffixes=("", "_mkt"))

    inv_latest = inv.drop_duplicates(subset=["ticker"], keep="last")
    base = base.merge(inv_latest[["ticker", "is_tradable", "investability_score", "reject_reason"]], on=["ticker"], how="left")

    if not news.empty:
        news_latest = news.drop_duplicates(subset=["candidate_uid"], keep="last")
        base["candidate_uid"] = base["award_uid"].astype(str) + "|" + base["ticker"].astype(str)
        base = base.merge(
            news_latest[["candidate_uid", "filing_status", "major_media_status"]],
            on=["candidate_uid"],
            how="left",
        )
    else:
        base["filing_status"] = pd.NA
        base["major_media_status"] = pd.NA

    # Gate: investability.
    min_inv = int(cfg.get("investability.min_score", 70))
    base["is_tradable"] = base["is_tradable"].fillna(False)
    base["investability_score"] = base["investability_score"].fillna(0)
    gated = base[(base["is_tradable"] == True) & (base["investability_score"] >= min_inv)].copy()

    def _safe_float(x):
        try:
            if x is None or (isinstance(x, float) and pd.isna(x)):
                return None
            return float(x)
        except Exception:
            return None

    rows = []
    for _, r in gated.iterrows():
        award_amt = _safe_float(r.get("award_amount"))
        obligation_amt = _safe_float(r.get("obligation_amount"))
        potential_total = _safe_float(r.get("potential_total_value"))
        mcap = _safe_float(r.get("market_cap"))
        adv = _safe_float(r.get("avg_dollar_volume_30d"))
        award_to_mcap = None
        if award_amt is not None and mcap and mcap > 0:
            award_to_mcap = award_amt / mcap

        material = materiality_points(award_to_mcap)
        obsc = obscurity_points(mcap)
        trad = tradability_points(adv)

        cq = classify_contract_quality(
            award_type=str(r.get("award_type") or "") or None,
            description=str(r.get("description") or "") or None,
            obligation_amount=obligation_amt,
            award_amount=award_amt,
            potential_total_value=potential_total,
        )
        contract_quality = cq.score

        # News silence (15): approximate from 8-K + major media (PR not implemented yet)
        news_silence = 0
        if str(r.get("filing_status") or "") == "no_8k":
            news_silence += 4
        if str(r.get("major_media_status") or "") == "none":
            news_silence += 3
        # PR: unknown in v0 => +0
        # Add a small baseline so this component isn't always tiny.
        news_silence += 4
        signal = material + obsc + trad + contract_quality + news_silence

        reason_bits = []
        if award_to_mcap is not None:
            if award_to_mcap >= 0.02:
                reason_bits.append("Contract is large enough to matter compared with company size.")
            else:
                reason_bits.append("Contract is probably small compared with company size.")
        if cq.label in {"new_funded_award", "task_order", "delivery_order"}:
            reason_bits.append("Contract quality looks useful, not just a vague ceiling.")
        elif cq.label in {"modification", "idiq_or_ceiling"}:
            reason_bits.append("Signal is weaker because this may be a modification or ceiling-style award.")
        if mcap is not None and mcap < 2_000_000_000:
            reason_bits.append("Company is small enough that good news can move the stock.")
        if adv is not None and adv > 1_000_000:
            reason_bits.append("Stock is liquid enough for a realistic paper trade.")

        rows.append(
            {
                "candidate_uid": f"{r.get('award_uid')}|{r.get('ticker')}",
                "award_uid": r.get("award_uid"),
                "ticker": r.get("ticker"),
                "investability_score": int(r.get("investability_score") or 0),
                "materiality_score": material,
                "news_silence_score": news_silence,
                "contract_quality_score": contract_quality,
                "contract_quality_label": cq.label,
                "contract_ceiling_only": cq.ceiling_only,
                "obscurity_score": obsc,
                "tradability_score": trad,
                "signal_score": int(signal),
                "award_to_market_cap": award_to_mcap,
                "status": "watch" if signal >= int(cfg.get("signal.min_signal_score", 70)) else "needs_review",
                "reasons": " ".join(reason_bits),
                "scored_at": datetime.utcnow().isoformat(),
                "signal_date": r.get("asof_date"),
                "company_name": r.get("company_name"),
                "recipient_name": r.get("recipient_name"),
                "agency": r.get("agency"),
                "award_amount": award_amt,
                "market_cap": mcap,
                "avg_dollar_volume_30d": adv,
                "share_price": _safe_float(r.get("price")),
                "exchange": r.get("exchange"),
            }
        )

    scored = pd.DataFrame(rows)
    scored_path = p.processed_dir / "scored_candidates.csv"
    atomic_write_csv(scored, scored_path)

    if not scored.empty:
        watch = scored[scored["signal_score"] >= int(cfg.get("signal.min_signal_score", 70))].copy()
        watch.sort_values(by=["signal_score"], ascending=False, inplace=True)
        watch = watch.head(int(cfg.get("signal.max_daily_watchlist", 25)))
    else:
        watch = scored
    watch_path = p.processed_dir / "watchlist.csv"
    atomic_write_csv(watch, watch_path)

    print(f"wrote {len(scored)} scored candidates and {len(watch)} watchlist rows")


if __name__ == "__main__":
    main()
