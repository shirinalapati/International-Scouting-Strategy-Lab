"""Data coverage and selection-bias audit (run before any substantive analysis).

Independent completeness check
------------------------------
The transaction log is the only source of league-wide signing records, so its completeness is
estimated against an independent population: internationally born, undrafted players who make
their affiliated debut in a given season (from season roster lists). Almost every international
amateur who plays professionally debuts within a year of signing, so the share of debutants
with a recorded signing estimates transaction-log coverage for the matching signing period.

Signing periods whose matching debut season, and every later one, has capture >= 0.85 (config)
are labelled "relatively comprehensive within scope"; the rest are "partial signing coverage".
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from research.cleaning.normalize import normalize_country
from research.common.config import INTERIM, PROCESSED, load_config


def _affiliated_rosters() -> pd.DataFrame:
    """Season roster rows, dropping Mexican League rows (no MLB parent organization)."""
    from research.common.teams import ORGS

    r = pd.read_parquet(INTERIM / "season_rosters.parquet")
    teams = pd.read_parquet(INTERIM / "teams_by_season.parquet")
    lmb = set(teams.loc[(teams.sport_id == 11) & ~teams.parent_org_id.isin(list(ORGS)), "team_id"])
    return r[~((r.sport_id == 11) & r.current_team_id.isin(lmb))].copy()


def international_debutants() -> pd.DataFrame:
    cfg = load_config()
    r = _affiliated_rosters()
    r["bc"] = r.birth_country.map(normalize_country)
    g = r.groupby("person_id").agg(
        debut_season=("season", "min"),
        birth_country=("bc", "first"),
        drafted=("draft_year", lambda s: s.notna().any()),
        birth_date=("birth_date", "first"),
        full_name=("full_name", "first"),
    )
    g = g[g.birth_country.notna() & ~g.birth_country.isin(cfg["scope"]["draft_jurisdictions"]) & ~g.drafted]
    age = (pd.to_datetime(g.debut_season.astype(str) + "-07-01") - pd.to_datetime(g.birth_date)).dt.days / 365.2425
    g = g[(age >= 16) & (age < 25)].copy()
    g["age_at_debut"] = age
    return g


def debut_capture(signings: pd.DataFrame) -> pd.DataFrame:
    deb = international_debutants()
    intl_signed = set(signings.loc[~signings.born_in_draft_jurisdiction, "mlbam_id"].astype(int))
    deb["captured"] = deb.index.isin(intl_signed)
    t = (
        deb[deb.debut_season >= 2011]
        .groupby("debut_season")
        .agg(international_debutants=("captured", "size"), with_recorded_signing=("captured", "sum"))
    )
    t["capture_rate"] = t.with_recorded_signing / t.international_debutants
    return t.reset_index()


def debut_season_for_period(open_year: int, era: str) -> int:
    season = open_year + 1 if era == "July 2" else open_year
    return 2021 if season == 2020 else season


def coverage_by_period(signings: pd.DataFrame, ranked: pd.DataFrame, outcomes: pd.DataFrame) -> pd.DataFrame:
    cfg = load_config()
    thr = cfg["analysis"]["comprehensive_capture_rate"]
    cap = debut_capture(signings).set_index("debut_season")["capture_rate"]
    rows = []
    for (open_year, label, era), g in signings.groupby(["period_open_year", "period_label", "period_era"]):
        ds = debut_season_for_period(open_year, era)
        rk = ranked[ranked.list_year == open_year]
        o = outcomes[outcomes.mlbam_id.isin(g.mlbam_id)]
        capture = cap.get(ds, np.nan)
        rows.append(
            {
                "period_open_year": open_year,
                "period_label": label,
                "era": era,
                "recorded_signings": len(g),
                "organizations": g.signing_org_id.nunique(),
                "birth_countries": g.birth_country.nunique(),
                "matching_debut_season": ds,
                "debut_capture_rate": round(float(capture), 3) if pd.notna(capture) else None,
                "ranked_prospects_listed": len(rk),
                "ranked_found_in_log": int(rk.in_transaction_scope.sum()) if len(rk) else 0,
                "disclosed_bonuses": int(rk.bonus_disclosed.sum()) if len(rk) else 0,
                "disclosed_bonus_share_of_signings": round(rk.bonus_disclosed.sum() / len(g), 4) if len(g) else None,
                "linked_to_professional_record": int(o.mlbam_id.notna().sum()),
                "appeared_in_affiliated_games": int((o.pathway_status != "Never appeared").sum()),
                "eligible_5_season": bool(o.eligible_5.all()) if len(o) else False,
                "eligible_7_season": bool(o.eligible_7.all()) if len(o) else False,
            }
        )
    df = pd.DataFrame(rows).sort_values("period_open_year").reset_index(drop=True)
    # A period is "relatively comprehensive" only if its matching debut class and every later one
    # clear the threshold: an isolated high year (2011-12) followed by renewed gaps is still partial.
    meets = df.debut_capture_rate.fillna(0) >= thr
    sustained = meets[::-1].cummin()[::-1]
    df["coverage_class"] = np.where(sustained, "Relatively comprehensive within scope", "Partial signing coverage")

    def defensible(r):
        uses = ["ranked-prospect bonus distribution" if r.disclosed_bonuses else None]
        if r.coverage_class.startswith("Relatively"):
            uses += ["market volume and composition", "organization participation"]
            if r.eligible_7_season:
                uses += ["7-season MLB attainment"]
            if r.eligible_5_season:
                uses += ["5-season Double-A attainment"]
        else:
            uses += ["descriptive only (partial coverage)"]
        return "; ".join(u for u in uses if u)

    df["defensible_analyses"] = df.apply(defensible, axis=1)
    return df


def selection_check_partial_years(signings: pd.DataFrame) -> pd.DataFrame:
    """Compare debutants with vs. without a recorded signing, by debut season.

    If the early transaction log captured mainly higher-profile players, recorded debutants would
    reach higher levels than debutants without a recorded signing. Levels reached come from the
    independent season roster lists (highest level on any affiliated roster through 2026).
    """
    from research.cleaning.outcomes import LEVEL_OF_SPORT

    deb = international_debutants()
    deb = deb[(deb.debut_season >= 2011) & (deb.debut_season <= 2019)]
    r = _affiliated_rosters()
    r["level"] = r.sport_id.map(LEVEL_OF_SPORT)
    top = r.groupby("person_id")["level"].max()
    deb["highest_level"] = top.reindex(deb.index)
    deb["recorded"] = deb.index.isin(set(signings.mlbam_id.astype(int)))
    deb["reached_aa"] = deb.highest_level >= 5
    deb["reached_mlb"] = deb.highest_level >= 7
    t = deb.groupby(["debut_season", "recorded"]).agg(
        players=("reached_aa", "size"), reached_aa=("reached_aa", "mean"), reached_mlb=("reached_mlb", "mean")
    )
    return t.reset_index()
