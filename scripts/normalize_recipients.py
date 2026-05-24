from __future__ import annotations

from datetime import datetime

import pandas as pd

from earlybird.csv_store import atomic_write_csv, read_csv
from earlybird.ids import recipient_uid
from earlybird.normalize import normalize_org_name
from earlybird.paths import paths


def main() -> None:
    p = paths()
    awards_path = p.processed_dir / "awards.csv"
    awards = read_csv(awards_path)
    if awards.empty:
        print("no awards.csv yet")
        return

    # Build recipients.csv
    rec_rows = []
    for _, r in awards.iterrows():
        name = str(r.get("recipient_name") or "").strip()
        if not name:
            continue
        norm = normalize_org_name(name)
        uei = str(r.get("recipient_uei") or "").strip() or None
        cage = str(r.get("recipient_cage") or "").strip() or None
        rec_rows.append(
            {
                "recipient_uid": recipient_uid(norm, uei=uei, cage=cage),
                "legal_name": name,
                "normalized_name": norm,
                "uei": uei or pd.NA,
                "cage": cage or pd.NA,
                "last_seen_at": datetime.utcnow().isoformat(),
            }
        )
    rec = pd.DataFrame(rec_rows).drop_duplicates(subset=["recipient_uid"], keep="first")
    recipients_path = p.processed_dir / "recipients.csv"
    atomic_write_csv(rec, recipients_path)

    # Backfill recipient_uid in awards.csv by normalized name.
    awards["recipient_normalized"] = awards["recipient_name"].fillna("").astype(str).map(normalize_org_name)
    rec_map = rec.set_index("normalized_name")["recipient_uid"].to_dict()
    awards["recipient_uid"] = awards["recipient_normalized"].map(rec_map)
    atomic_write_csv(awards, awards_path)
    print(f"wrote recipients to {recipients_path} and updated {awards_path}")


if __name__ == "__main__":
    main()
