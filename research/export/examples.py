"""Verified player examples.

Each example uses only documented facts: the signing record (MLB transaction log), the reported
bonus (MLB.com tracker or, where noted, a dated MLB.com article), and affiliated levels / MLB
debut from the MLB Stats API. No scouting reports or expectations are invented. Examples
illustrate population-level findings; they are not evidence on their own.
"""

from __future__ import annotations

import pandas as pd

from research.common.config import INTERIM
from research.common.teams import org_name

EXAMPLES = [
    {
        "mlbam_id": 665489,
        "role": "High reported bonus, became an MLB regular",
        "bonus_source": "MLB.com July 2, 2015 signing tracker",
        "bonus_url": "https://www.mlb.com/news/clubs-sign-top-july-2-international-prospects/c-134058394",
        "note": "Born in Montreal, Canada; listed by MLB.com as a Dominican Republic prospect, a reminder that birth country and signing market differ.",
    },
    {
        "mlbam_id": 682829,
        "role": "Small bonus, outperformed the bonus scale",
        "bonus_override": 65000,
        "bonus_source": "MLB.com, \"How the Reds scouted top prospect Elly De La Cruz\" (June 11, 2023)",
        "bonus_url": "https://www.mlb.com/news/how-the-reds-scouted-top-prospect-elly-de-la-cruz",
        "note": "Not on MLB.com's 2018 list of $300,000+ signings. The club was limited to bonuses of $300,000 or less that period after exceeding a prior pool.",
    },
    {
        "mlbam_id": 691178,
        "role": "High reported bonus, development stalled early",
        "bonus_source": "MLB.com July 2, 2019 signing tracker",
        "bonus_url": "https://www.mlb.com/news/international-prospect-signings-july-2-2019",
        "note": "Shown to illustrate the spread of outcomes within the top bonus tier, not to judge the player.",
    },
    {
        "mlbam_id": 815888,
        "role": "Recent signing, outcome unresolved",
        "bonus_source": "MLB.com January 2024 signing tracker",
        "bonus_url": "https://www.mlb.com/news/mlb-international-prospects-signing-day-2024",
        "note": "Follow-up is incomplete; this signing cannot yet be classified as a success or otherwise.",
    },
]


def build_examples(df: pd.DataFrame) -> list[dict]:
    bios = pd.read_parquet(INTERIM / "bios_scope.parquet").drop_duplicates("person_id", keep="last").set_index("person_id")
    out = []
    for ex in EXAMPLES:
        r = df[df.mlbam_id == ex["mlbam_id"]]
        if r.empty:
            continue
        r = r.iloc[0]
        bonus = ex.get("bonus_override", r.reported_bonus_usd)
        aa = r.first_season_aa if pd.notna(r.first_season_aa) else None
        if r.highest_level == 7:
            outcome = f"MLB debut {r.mlb_debut_date}; {int(r.mlb_playing_time):,} MLB plate appearances and batters faced through 2026."
        elif r.pathway_status == "Active":
            outcome = f"Highest level so far: {r.highest_level_name}" + (f" (first reached Double-A in {int(aa)})" if aa else "") + "; still active."
        else:
            outcome = f"Highest level: {r.highest_level_name}; no affiliated appearance since {int(r.last_affiliated_season)}."
        out.append({
            "mlbam_id": int(r.mlbam_id), "name": r.player_name, "role": ex["role"],
            "signed": f"{org_name(r.signing_org_id)}, {r.signing_date} ({r.period_label} period)",
            "birth_place": f"{bios.birth_city.get(r.mlbam_id) or ''}, {r.birth_country}".strip(", "),
            "bonus_usd": float(bonus) if pd.notna(bonus) else None,
            "bonus_source": ex["bonus_source"], "bonus_url": ex["bonus_url"],
            "highest_level": r.highest_level_name, "pathway_status": r.pathway_status,
            "followup_seasons": int(r.followup_seasons), "outcome": outcome, "note": ex["note"],
            "player_url": f"https://www.mlb.com/player/{int(r.mlbam_id)}",
        })
    return out
