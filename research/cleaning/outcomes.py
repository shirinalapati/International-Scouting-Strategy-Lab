"""Professional development outcomes for each in-scope signing.

Level mapping (MLB Stats API sport ids). The 2021 minor league restructuring removed the
short-season A and Rookie Advanced classifications and renamed Low-A to Single-A (2022). Levels
are therefore mapped onto a common ladder:

    1 Rookie (DSL / complex leagues; sport 16)
    2 Rookie Advanced or Short-season A (sports 5442, 15; pre-2021 only)
    3 Single-A, formerly Low-A or Class A (sport 14)        <- "full-season" from here
    4 High-A, formerly Class A Advanced (sport 13)
    5 Double-A (sport 12)
    6 Triple-A (sport 11)
    7 MLB (sport 1, or a recorded MLB debut date)

Follow-up is counted in playable seasons after signing (research/cleaning/periods.py); the
cancelled 2020 minor league season is not counted. A player reaches a milestone "within H
seasons" if he first appears at that level no later than his H-th playable season. Players are
eligible for an H-season measure only when that season has been completed (last observed
season: 2026). Recent signings are therefore "follow-up incomplete", never "unsuccessful".

Pathway status as of the cutoff:
    - Reached MLB
    - Active: appeared in an affiliated game in 2025 or 2026
    - Left affiliated ball: last affiliated appearance in 2024 or earlier
    - Never appeared: signed but no affiliated game on record
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from research.cleaning.periods import first_calendar_season, nth_playable_season, playable_seasons_between
from research.common.config import INTERIM, PROCESSED, load_config
from research.common.teams import ORGS

LEVEL_OF_SPORT = {16: 1, 5442: 2, 15: 2, 14: 3, 13: 4, 12: 5, 11: 6, 1: 7}
LEVEL_NAMES = {
    0: "No affiliated games",
    1: "Rookie / DSL",
    2: "Rookie Adv. / Short-season A",
    3: "Single-A",
    4: "High-A",
    5: "Double-A",
    6: "Triple-A",
    7: "MLB",
}
MILESTONES = {"full_season": 3, "high_a": 4, "aa": 5, "aaa": 6, "mlb": 7}


def _ip_to_outs(ip) -> float:
    if ip is None or (isinstance(ip, float) and np.isnan(ip)):
        return 0.0
    s = str(ip)
    whole, _, frac = s.partition(".")
    return int(whole or 0) * 3 + int(frac or 0)


def build_outcomes(signings: pd.DataFrame) -> pd.DataFrame:
    cfg = load_config()
    last_season = cfg["scope"]["last_observed_season"]
    milb = pd.read_parquet(INTERIM / "stats_milb.parquet")
    mlb = pd.read_parquet(INTERIM / "stats_mlb.parquet")
    bios = pd.read_parquet(INTERIM / "bios_scope.parquet").drop_duplicates("person_id")

    stats = pd.concat([milb, mlb], ignore_index=True)
    stats = stats[stats.person_id.isin(signings.mlbam_id)]
    # Only MLB-affiliated team-seasons count (excludes the Mexican League, which the Stats API
    # classified as Triple-A through 2020 although it has no MLB parent organization).
    teams = pd.read_parquet(INTERIM / "teams_by_season.parquet")
    aff = teams[teams.parent_org_id.isin(list(ORGS))][["season", "team_id"]].drop_duplicates()
    aff["aff"] = True
    stats = stats.merge(aff, on=["season", "team_id"], how="left")
    stats = stats[(stats.sport_id == 1) | stats.aff.eq(True)].drop(columns="aff")
    stats["level"] = stats.sport_id.map(LEVEL_OF_SPORT)
    stats = stats.dropna(subset=["level"])
    stats["level"] = stats["level"].astype(int)

    first_level = stats.groupby(["person_id", "level"]).season.min().unstack()
    agg = stats.groupby("person_id").agg(
        first_affiliated_season=("season", "min"),
        last_affiliated_season=("season", "max"),
        n_affiliated_seasons=("season", "nunique"),
        highest_level=("level", "max"),
    )
    mlb_only = mlb[mlb.person_id.isin(signings.mlbam_id)].copy()
    mlb_only["outs"] = mlb_only.innings_pitched.map(_ip_to_outs)
    mlb_tot = mlb_only.groupby("person_id").agg(
        mlb_games=("games", "sum"),
        mlb_plate_appearances=("plate_appearances", lambda s: s.fillna(0).sum()),
        mlb_batters_faced=("batters_faced", lambda s: s.fillna(0).sum()),
        mlb_outs=("outs", "sum"),
        mlb_seasons=("season", "nunique"),
        mlb_last_season=("season", "max"),
    )
    # A player can appear in both hitting and pitching splits; games are counted per group, so
    # use the larger group total as the game count.
    g_by_group = mlb_only.groupby(["person_id", "group"]).games.sum().unstack().fillna(0)
    mlb_tot["mlb_games"] = g_by_group.max(axis=1).reindex(mlb_tot.index)

    out = signings[["mlbam_id", "signing_date", "first_playable_season", "period_open_year"]].copy()
    out = out.merge(agg, left_on="mlbam_id", right_index=True, how="left")
    out = out.merge(mlb_tot, left_on="mlbam_id", right_index=True, how="left")
    debut = bios.set_index("person_id")["mlb_debut_date"]
    out["mlb_debut_date"] = out.mlbam_id.map(debut)
    out["mlb_debut_season"] = pd.to_datetime(out.mlb_debut_date, errors="coerce").dt.year

    for name, lvl in MILESTONES.items():
        col = f"first_season_{name}"
        # First season at this level or any higher level (a player can skip a level).
        higher = [c for c in first_level.columns if c >= lvl]
        s = first_level[higher].min(axis=1) if higher else pd.Series(dtype=float)
        out[col] = out.mlbam_id.map(s)
    # MLB debut dates are authoritative for MLB attainment.
    out["first_season_mlb"] = out[["first_season_mlb", "mlb_debut_season"]].min(axis=1)
    for name, lvl in MILESTONES.items():
        if name == "mlb":
            continue
        col = f"first_season_{name}"
        out[col] = out[[col, "first_season_mlb"]].min(axis=1)

    out["highest_level"] = out.highest_level.fillna(0).astype(int)
    out.loc[out.mlb_debut_season.notna(), "highest_level"] = 7
    out["highest_level_name"] = out.highest_level.map(LEVEL_NAMES)
    for c in ("mlb_games", "mlb_plate_appearances", "mlb_batters_faced", "mlb_outs", "mlb_seasons"):
        out[c] = out[c].fillna(0)
    out["mlb_playing_time"] = out.mlb_plate_appearances + out.mlb_batters_faced

    signing_year = pd.to_datetime(out.signing_date).dt.year
    out["prior_affiliated_stats"] = out.first_affiliated_season < signing_year

    def status(r):
        if r.highest_level == 7:
            return "Reached MLB"
        if pd.isna(r.last_affiliated_season):
            return "Never appeared"
        if r.last_affiliated_season >= last_season - 1:
            return "Active"
        return "Left affiliated ball"

    out["pathway_status"] = out.apply(status, axis=1)
    out["followup_seasons"] = [playable_seasons_between(int(f), last_season) for f in out.first_playable_season]
    birth = pd.to_datetime(signings.set_index("mlbam_id").birth_date.reindex(out.mlbam_id).values, errors="coerce")
    first_cal = np.array([first_calendar_season(pd.Timestamp(d).date()) for d in out.signing_date])
    # MLB playing time by season, for fixed-window totals.
    mlb_pt = mlb_only.assign(pt=mlb_only.plate_appearances.fillna(0) + mlb_only.batters_faced.fillna(0))
    mlb_pt = mlb_pt.groupby(["person_id", "season"]).pt.sum().reset_index()
    for h in cfg["outcomes"]["supplementary_horizons"]:
        # Primary convention: playable seasons (2020 skipped). Alternative: calendar seasons
        # (2020 counted). Both are kept because results spanning 2020 depend on the choice.
        for suffix, hs in (
            ("", np.array([nth_playable_season(int(f), h) for f in out.first_playable_season])),
            ("_cal", first_cal + h - 1),
        ):
            out[f"horizon_{h}{suffix}_season"] = hs
            out[f"eligible_{h}{suffix}"] = hs <= last_season
            out[f"age_end_{h}{suffix}"] = (pd.to_datetime([f"{int(x)}-07-01" for x in hs]) - birth).days / 365.2425
            for name in MILESTONES:
                reached = out[f"first_season_{name}"].notna() & (out[f"first_season_{name}"] <= hs)
                out[f"reached_{name}_by_{h}{suffix}"] = np.where(out[f"eligible_{h}{suffix}"], reached, np.nan)
    # MLB playing time within the seven-season window (fixed window for every class).
    win7 = out[["mlbam_id", "horizon_7_season", "horizon_7_cal_season"]]
    m = mlb_pt.merge(win7, left_on="person_id", right_on="mlbam_id")
    out["mlb_pt_within_7"] = out.mlbam_id.map(m[m.season <= m.horizon_7_season].groupby("mlbam_id").pt.sum()).fillna(0)
    out["mlb_pt_within_7_cal"] = out.mlbam_id.map(m[m.season <= m.horizon_7_cal_season].groupby("mlbam_id").pt.sum()).fillna(0)

    # Event-time representation (playable seasons) for cumulative-incidence estimates.
    def k_of(season, first):
        if pd.isna(season):
            return np.nan
        return max(1, playable_seasons_between(int(first), int(season)))

    for name in ("aa", "mlb"):
        out[f"k_{name}"] = [k_of(s, f) for s, f in zip(out[f"first_season_{name}"], out.first_playable_season)]
    out["k_exit"] = np.where(
        out.pathway_status.isin(["Left affiliated ball", "Never appeared"]),
        [
            (playable_seasons_between(int(f), int(l)) + 1) if pd.notna(l) else 1
            for f, l in zip(out.first_playable_season, out.last_affiliated_season)
        ],
        np.nan,
    )
    out["k_censor"] = out.followup_seasons
    out["outcome_cutoff"] = cfg["scope"]["outcome_cutoff_date"]
    out.to_parquet(INTERIM / "outcomes.parquet", index=False)
    return out
