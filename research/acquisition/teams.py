"""Season-specific team directory: maps affiliates (e.g. DSL clubs) to their MLB parent organization."""

from __future__ import annotations

import pandas as pd

from research.acquisition.http import client
from research.common.config import INTERIM

TEAMS = "https://statsapi.mlb.com/api/v1/teams?sportIds=1,11,12,13,14,15,16,5442&season={season}"


def fetch_teams(first: int = 2009, last: int = 2026) -> pd.DataFrame:
    http = client()
    rows = []
    for season in range(first, last + 1):
        resp = http.get(TEAMS.format(season=season))
        for t in resp.json().get("teams", []):
            sport = (t.get("sport") or {}).get("id")
            parent_id = t.get("id") if sport == 1 else t.get("parentOrgId")
            rows.append(
                {
                    "season": season,
                    "team_id": t.get("id"),
                    "team_name": t.get("name"),
                    "abbreviation": t.get("abbreviation"),
                    "sport_id": sport,
                    "league_name": (t.get("league") or {}).get("name"),
                    "parent_org_id": parent_id,
                    "parent_org_name": t.get("name") if sport == 1 else t.get("parentOrgName"),
                }
            )
    df = pd.DataFrame(rows)
    out = INTERIM / "teams_by_season.parquet"
    df.to_parquet(out, index=False)
    print(f"teams: {len(df):,} rows -> {out}")
    return df


if __name__ == "__main__":
    fetch_teams()
