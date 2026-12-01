"""Resolve one reported bonus per ranked prospect, keeping every source value for audit.

Source precedence (highest first):
1. The most recently published MLB.com signing tracker entry for that list year with an amount
   (later trackers reflect deals that were finalized after signing day).
2. Earlier MLB.com tracker entries.
3. A bonus extracted from the player's MLB Pipeline list-year scouting bio
   (research/cleaning/bio_bonus.py). Used only when no tracker reports an amount.

Missing bonuses stay missing. They are never set to zero.
"""

from __future__ import annotations

import re
from datetime import datetime

import numpy as np
import pandas as pd

from research.cleaning.bio_bonus import extract_bonus, list_year_bio
from research.common.teams import org_from_abbreviation, org_from_nickname

SIGNED_RE = re.compile(r"^\s*([A-Za-z]+\.?\s+\d{1,2},\s+\d{4})\s*-\s*([A-Z]{2,3})\s*$")


def parse_signed_note(note: str | None) -> tuple[str | None, int | None]:
    if not isinstance(note, str):
        return None, None
    m = SIGNED_RE.match(note)
    if not m:
        return None, None
    raw_date, abbr = m.group(1), m.group(2)
    txt = raw_date.replace("Sept.", "Sep.").replace(".", "")
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(txt, fmt).date().isoformat(), org_from_abbreviation(abbr)
        except ValueError:
            continue
    return None, org_from_abbreviation(abbr)


def resolve_bonuses(rankings: pd.DataFrame, linked: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rk = rankings.copy()
    parsed = rk.signed_note.map(parse_signed_note)
    rk["signed_date_note"] = [p[0] for p in parsed]
    rk["signed_org_note"] = [p[1] for p in parsed]
    bio = [extract_bonus(list_year_bio(b, y), f, l) for b, y, f, l in zip(rk.bios_json, rk.list_year, rk.first_name, rk.last_name)]
    rk["bio_bonus_usd"] = [b[0] for b in bio]
    rk["bio_bonus_status"] = [b[1] for b in bio]

    good = linked[linked.match_confidence.isin(["exact", "high", "medium", "reviewed"])].copy()
    good["club_org"] = good.club.map(org_from_nickname)
    audit_rows = []
    resolved = []
    for _, r in rk.iterrows():
        reps = good[(good.list_year == r.list_year) & (good.mlbam_id == r.mlbam_id)].sort_values("source_order")
        with_amt = reps[reps.amount_usd.notna()]
        for _, rep in reps.iterrows():
            audit_rows.append({
                "list_year": r.list_year, "mlbam_id": r.mlbam_id, "source": "MLB.com signing tracker",
                "source_url": rep.source_url, "source_published": rep.source_published,
                "reported_name": rep["name"], "reported_club": rep.club, "amount_usd": rep.amount_usd,
                "amount_text": rep.amount_text, "markers": rep.markers, "match_confidence": rep.match_confidence,
            })
        if pd.notna(r.bio_bonus_usd):
            audit_rows.append({
                "list_year": r.list_year, "mlbam_id": r.mlbam_id, "source": "MLB Pipeline profile text",
                "source_url": r.source_url, "source_published": None, "reported_name": None,
                "reported_club": None, "amount_usd": r.bio_bonus_usd, "amount_text": None,
                "markers": None, "match_confidence": "exact",
            })
        amount, source, url = None, "Not reported", None
        tracker_values = with_amt.amount_usd.tolist()
        if len(with_amt):
            top = with_amt.iloc[-1]  # latest published tracker entry
            amount, source, url = float(top.amount_usd), "MLB.com signing tracker", top.source_url
        elif pd.notna(r.bio_bonus_usd):
            amount, source, url = float(r.bio_bonus_usd), "MLB Pipeline profile text", r.source_url
        conflict_trackers = len(set(round(v, -3) for v in tracker_values)) > 1
        conflict_bio = (
            len(tracker_values) > 0 and pd.notna(r.bio_bonus_usd)
            and abs(tracker_values[-1] - r.bio_bonus_usd) / tracker_values[-1] > 0.02
        )
        club_org = reps.club_org.dropna()
        resolved.append({
            "list_year": r.list_year, "rank": r["rank"], "list_size": r.list_size, "mlbam_id": r.mlbam_id,
            "player_name": f"{r.first_name} {r.last_name}", "birth_country_list": r.birth_country,
            "position_list": r.position, "signed_note": r.signed_note, "signed_date_note": r.signed_date_note,
            "signed_org_note": r.signed_org_note,
            "tracker_club_org": int(club_org.iloc[-1]) if len(club_org) else None,
            "reported_bonus_usd": amount, "bonus_source": source, "bonus_source_url": url,
            "n_tracker_reports": len(reps), "n_tracker_amounts": len(with_amt),
            "bio_bonus_usd": r.bio_bonus_usd, "bio_bonus_status": r.bio_bonus_status,
            "conflict_between_trackers": conflict_trackers, "conflict_tracker_vs_bio": bool(conflict_bio),
            "ranking_source_url": r.source_url,
        })
    out = pd.DataFrame(resolved)
    out["reported_bonus_usd"] = out["reported_bonus_usd"].astype(float)
    out["bonus_disclosed"] = out.reported_bonus_usd.notna()
    return out, pd.DataFrame(audit_rows)
