"""Player biographies and professional statistics from the MLB Stats API.

Three request types, all batched by person id and cached on disk:

* biographies: birth date, birth country, position, draft year, MLB debut date
* minor league year-by-year statistics (all affiliated levels, hitting and pitching)
* MLB year-by-year statistics for players with an MLB debut
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from research.acquisition.http import client
from research.common.config import INTERIM, load_config

PEOPLE = "https://statsapi.mlb.com/api/v1/people?personIds={ids}"
MILB_HYDRATE = "&hydrate=stats(group=[hitting,pitching],type=[yearByYear],leagueListId=milb_all)"
MLB_HYDRATE = "&hydrate=stats(group=[hitting,pitching],type=[yearByYear],sportId=1)"

# Affiliated levels we track. Winter leagues (17), independent (23) and international play (51)
# are excluded because they are not part of the affiliated development pathway.
AFFILIATED_SPORT_IDS = {1, 11, 12, 13, 14, 15, 16, 5442}


def _batches(ids: Iterable[int], size: int):
    ids = sorted({int(i) for i in ids})
    for i in range(0, len(ids), size):
        yield ids[i : i + size]


def _bio_row(p: dict, retrieved_at: str) -> dict:
    pos = p.get("primaryPosition") or {}
    return {
        "person_id": p.get("id"),
        "full_name": p.get("fullName"),
        "first_name": p.get("firstName"),
        "last_name": p.get("lastName"),
        "use_name": p.get("useName"),
        "use_last_name": p.get("useLastName"),
        "middle_name": p.get("middleName"),
        "name_matrilineal": p.get("nameMatrilineal"),
        "name_suffix": p.get("nameSuffix"),
        "birth_date": p.get("birthDate"),
        "birth_city": p.get("birthCity"),
        "birth_country": p.get("birthCountry"),
        "primary_position": pos.get("abbreviation"),
        "position_type": pos.get("type"),
        "draft_year": p.get("draftYear"),
        "mlb_debut_date": p.get("mlbDebutDate"),
        "last_played_date": p.get("lastPlayedDate"),
        "active": p.get("active"),
        "bio_retrieved_at": retrieved_at,
    }


def fetch_bios(person_ids: Iterable[int], batch_size: int = 100) -> pd.DataFrame:
    http = client()
    rows = []
    for batch in _batches(person_ids, batch_size):
        resp = http.get(PEOPLE.format(ids=",".join(map(str, batch))))
        for p in resp.json().get("people", []):
            rows.append(_bio_row(p, resp.retrieved_at))
    return pd.DataFrame(rows)


def _stat_rows(p: dict, retrieved_at: str) -> list[dict]:
    out = []
    for block in p.get("stats", []) or []:
        group = (block.get("group") or {}).get("displayName")
        for sp in block.get("splits", []) or []:
            sport = (sp.get("sport") or {}).get("id")
            team = sp.get("team") or {}
            if sport not in AFFILIATED_SPORT_IDS or not team.get("id"):
                continue  # skip aggregate rows and non-affiliated play
            st = sp.get("stat") or {}
            out.append(
                {
                    "person_id": p.get("id"),
                    # A few splits carry suffixed seasons such as "2018.1"; keep the raw value.
                    "season": int(str(sp.get("season")).split(".")[0]),
                    "season_raw": str(sp.get("season")),
                    "sport_id": sport,
                    "league_id": (sp.get("league") or {}).get("id"),
                    "league_name": (sp.get("league") or {}).get("name"),
                    "team_id": team.get("id"),
                    "team_name": team.get("name"),
                    "group": group,
                    "games": st.get("gamesPlayed"),
                    "plate_appearances": st.get("plateAppearances"),
                    "innings_pitched": st.get("inningsPitched"),
                    "batters_faced": st.get("battersFaced"),
                    "stats_retrieved_at": retrieved_at,
                }
            )
    return out


def fetch_stats(person_ids: Iterable[int], level: str, batch_size: int | None = None) -> pd.DataFrame:
    """Year-by-year affiliated statistics. ``level`` is 'milb' or 'mlb'."""
    cfg = load_config()["acquisition"]
    size = batch_size or cfg["people_batch_size"]
    hydrate = MILB_HYDRATE if level == "milb" else MLB_HYDRATE
    http = client()
    rows = []
    for batch in _batches(person_ids, size):
        # Current-season data can still change; refresh it weekly. Older seasons are immutable.
        resp = http.get(PEOPLE.format(ids=",".join(map(str, batch))) + hydrate, max_age_days=30)
        for p in resp.json().get("people", []):
            rows.extend(_stat_rows(p, resp.retrieved_at))
    return pd.DataFrame(rows)


def save(df: pd.DataFrame, name: str) -> None:
    out = INTERIM / f"{name}.parquet"
    df.to_parquet(out, index=False)
    print(f"{name}: {len(df):,} rows -> {out}")
