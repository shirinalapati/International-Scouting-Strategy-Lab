"""Season player lists for every affiliated level (used for the independent coverage audit).

For each season and level, the MLB Stats API lists every player on an affiliated roster. The
earliest season in which a player appears approximates his professional debut season. The
coverage audit compares internationally born, undrafted debutants against the signing records
found in the transaction log, which gives an independent estimate of transaction-log coverage.
"""

from __future__ import annotations

import pandas as pd

from research.acquisition.http import client
from research.common.config import INTERIM

URL = "https://statsapi.mlb.com/api/v1/sports/{sport}/players?season={season}"
SPORTS = [1, 11, 12, 13, 14, 15, 5442, 16]


def fetch_rosters(first: int = 2006, last: int = 2026) -> pd.DataFrame:
    http = client()
    rows = []
    for season in range(first, last + 1):
        for sport in SPORTS:
            # The current season's lists may still change; refresh monthly.
            resp = http.get(URL.format(sport=sport, season=season), max_age_days=30 if season == last else None)
            for p in resp.json().get("people", []):
                rows.append(
                    {
                        "season": season,
                        "sport_id": sport,
                        "person_id": p.get("id"),
                        "full_name": p.get("fullName"),
                        "birth_date": p.get("birthDate"),
                        "birth_country": p.get("birthCountry"),
                        "draft_year": p.get("draftYear"),
                        "primary_position": (p.get("primaryPosition") or {}).get("abbreviation"),
                        "current_team_id": (p.get("currentTeam") or {}).get("id"),
                    }
                )
        print(f"  rosters {season}: cumulative rows {len(rows):,}")
    df = pd.DataFrame(rows)
    out = INTERIM / "season_rosters.parquet"
    df.to_parquet(out, index=False)
    print(f"season rosters: {len(df):,} rows -> {out}")
    return df


if __name__ == "__main__":
    fetch_rosters()
