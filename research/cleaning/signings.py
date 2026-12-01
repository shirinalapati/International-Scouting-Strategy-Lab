"""Build the international amateur signing table from the MLB transaction log.

Scope (all conditions must hold):

1. The transaction is a "Signed as Free Agent" (SFA) event with an affiliated club that is not a
   major league contract.
2. It is the player's first transaction with an affiliated club (records more than 31 days
   earlier disqualify it; pre-signing showcase-league records are ignored) and the player has no
   affiliated statistics in an earlier season (checked in outcomes.py).
3. The player was never drafted and was born outside the jurisdictions covered by the Rule 4
   draft (USA, Puerto Rico, Canada and U.S. territories), or was born in one of them but signed
   before age 17.5 (a domestic amateur cannot sign that young without being drafted, so these
   are international amateurs who resided abroad).
4. Age on the transaction date is between 15.5 and 22.999 years.
5. The transaction date is on or after July 2, 2010 (first complete period in the log).

Birth country is used as the market proxy. It is not the same thing as the country where a
player trained or was scouted; the ranked-prospect lists (which record a market) are used to
measure how often the two agree.
"""

from __future__ import annotations

import re
from datetime import date

import numpy as np
import pandas as pd

from research.cleaning.normalize import market_group, normalize_country
from research.cleaning.periods import first_playable_season, signing_period
from research.common.config import INTERIM, PROCESSED, load_config
from research.common.teams import ORGS

POS_RE = re.compile(r"signed free agent\s+([A-Z0-9]{1,3})\s+", re.IGNORECASE)
PITCHER_CODES = {"P", "RHP", "LHP", "SP", "RP"}


def position_at_signing(description: str | None) -> str | None:
    if not description:
        return None
    m = POS_RE.search(description)
    return m.group(1).upper() if m else None


def position_group(pos: str | None) -> str | None:
    if not pos:
        return None
    if pos in PITCHER_CODES:
        return "Pitcher"
    if pos in {"TWP"}:
        return "Two-way"
    return "Position player"


def age_years(birth: str | None, on: date) -> float | None:
    if not isinstance(birth, str) or not birth:
        return None
    b = date.fromisoformat(birth[:10])
    return round((on - b).days / 365.2425, 3)


def build_signings() -> tuple[pd.DataFrame, pd.DataFrame]:
    cfg = load_config()
    scope = cfg["scope"]
    tx = pd.read_parquet(INTERIM / "transactions_all.parquet")
    bios = pd.read_parquet(INTERIM / "bios_sfa.parquet")
    teams = pd.read_parquet(INTERIM / "teams_by_season.parquet")

    tx = tx.dropna(subset=["person_id", "date"]).copy()
    tx["date_dt"] = pd.to_datetime(tx["date"]).dt.date

    # Affiliated clubs = the 30 MLB organizations and their minor league affiliates. The Mexican
    # League (classified as Triple-A by the Stats API through 2020) has no MLB parent and is not
    # affiliated: its clubs' own signings are not MLB-organization signings. Recent prospects also
    # appear in MLB-run pre-signing showcase leagues (e.g. "High School Workout", "Red-South");
    # those amateur records are not professional transactions.
    affiliated = set(teams.loc[teams.parent_org_id.isin(list(ORGS)), "team_id"].dropna().astype(int))
    tx["affiliated"] = tx.to_team_id.isin(affiliated) | tx.from_team_id.isin(affiliated)

    # International amateurs sign minor league contracts. Some records omit the contract phrase,
    # so every SFA record except explicit major league contracts is eligible.
    sfa = tx[
        (tx.type_code == "SFA")
        & ~tx.description.str.contains("major league contract", case=False, na=False)
        & tx.affiliated
    ]
    sfa = sfa.sort_values(["person_id", "date_dt", "transaction_id"])
    first_sfa = sfa.groupby("person_id", as_index=False).first()
    n_sfa = sfa.groupby("person_id").size().rename("n_sfa_records")

    first_any = tx.sort_values(["person_id", "date_dt"]).groupby("person_id")["date_dt"].min().rename("first_any_tx")
    first_other = (
        tx[~tx.transaction_id.isin(sfa.transaction_id) & tx.affiliated]
        .groupby("person_id")["date_dt"].min().rename("first_other_tx")
    )
    pre_signing_showcase = (
        tx[~tx.affiliated].groupby("person_id").size().rename("n_pre_signing_showcase_records")
    )
    df = first_sfa.merge(first_any, on="person_id", how="left").merge(first_other, on="person_id", how="left")
    df = df.merge(n_sfa, on="person_id", how="left").merge(pre_signing_showcase, on="person_id", how="left")
    df["n_pre_signing_showcase_records"] = df["n_pre_signing_showcase_records"].fillna(0).astype(int)

    bios = bios.drop_duplicates("person_id")
    df = df.merge(bios, on="person_id", how="left", suffixes=("", "_bio"))

    df["birth_country_raw"] = df["birth_country"]
    df["birth_country"] = df["birth_country_raw"].map(normalize_country)
    # Assignments to the signing club are sometimes recorded a few days before the signing itself.
    # Only affiliated transactions more than 31 days before the signing disqualify a record.
    grace = pd.to_timedelta(31, unit="D")
    df["first_sfa_is_first_tx"] = df.first_other_tx.isna() | (
        pd.to_datetime(df.first_other_tx) >= pd.to_datetime(df.date_dt) - grace
    )
    df["signing_age"] = [age_years(b, d) for b, d in zip(df.birth_date, df.date_dt)]

    # Players born in a draft jurisdiction who sign as undrafted free agents before age 17.5 are
    # international amateurs who resided abroad (e.g. born in the U.S., raised in the Dominican
    # Republic). Domestic amateurs cannot sign that young without passing through the draft.
    born_draft = df.birth_country.isin(scope["draft_jurisdictions"])
    df["born_in_draft_jurisdiction"] = born_draft
    young_abroad = born_draft & (df.signing_age < 17.5)
    rules = [
        ("signed on or after 2010-07-02", df.date_dt >= date(2010, 7, 2)),
        ("biography available with birth country", df.birth_country.notna()),
        (
            "born outside draft jurisdictions (or born in one and signed undrafted before 17.5)",
            ~born_draft | young_abroad,
        ),
        ("never drafted", df.draft_year.isna()),
        ("signing is the first recorded transaction", df.first_sfa_is_first_tx),
        (
            "signing age 15.5-22.99",
            df.signing_age.between(scope["min_signing_age"], scope["max_signing_age"]),
        ),
    ]
    keep = pd.Series(True, index=df.index)
    audit_rows = [{"rule": "first non-major-league SFA with an affiliated club (all birthplaces)", "excluded": 0, "remaining": len(df)}]
    for name, mask in rules:
        new_keep = keep & mask.fillna(False)
        audit_rows.append({"rule": name, "excluded": int(keep.sum() - new_keep.sum()), "remaining": int(new_keep.sum())})
        keep = new_keep

    out = df[keep].copy()

    # Organization: map the signing club (often a DSL affiliate) to its MLB parent in that season.
    out["season_of_signing"] = [d.year for d in out.date_dt]
    t = teams[["season", "team_id", "parent_org_id", "parent_org_name", "sport_id"]].drop_duplicates(["season", "team_id"])
    out = out.merge(t, left_on=["season_of_signing", "to_team_id"], right_on=["season", "team_id"], how="left")
    missing = out.parent_org_id.isna()
    if missing.any():
        # Fall back to the nearest season in which the club appears.
        lookup = t.sort_values("season").groupby("team_id").agg({"parent_org_id": "last", "parent_org_name": "last"})
        out.loc[missing, "parent_org_id"] = out.loc[missing, "to_team_id"].map(lookup["parent_org_id"])
        out.loc[missing, "parent_org_name"] = out.loc[missing, "to_team_id"].map(lookup["parent_org_name"])
    mlb_names = teams[teams.sport_id == 1].sort_values("season").groupby("team_id")["team_name"].last()
    out["signing_org_id"] = out.parent_org_id.astype("Int64")
    out["signing_org"] = out.signing_org_id.map(mlb_names).fillna(out.parent_org_name)

    periods = [signing_period(d) for d in out.date_dt]
    out["period_open_year"] = [p.open_year for p in periods]
    out["period_label"] = [p.label for p in periods]
    out["period_era"] = [p.era for p in periods]
    out["days_from_period_open"] = [(d - p.start).days for d, p in zip(out.date_dt, periods)]
    out["first_playable_season"] = [first_playable_season(d) for d in out.date_dt]

    out["position_at_signing"] = out.description.map(position_at_signing)
    out["position_group"] = out.position_at_signing.map(position_group)
    out["market"] = out.birth_country.map(market_group)

    cols = {
        "person_id": "mlbam_id",
        "person_name": "source_name",
        "full_name": "player_name",
        "date": "signing_date",
        "transaction_id": "transaction_id",
        "description": "transaction_description",
        "to_team_id": "signing_club_id",
        "to_team_name": "signing_club_name",
        "retrieved_at": "retrieved_at",
    }
    out = out.rename(columns=cols)
    keep_cols = [
        "mlbam_id", "player_name", "source_name", "first_name", "last_name", "use_name", "use_last_name",
        "middle_name", "name_matrilineal", "name_suffix",
        "birth_country_raw", "birth_country", "born_in_draft_jurisdiction", "market", "birth_date", "signing_age",
        "position_at_signing", "position_group", "primary_position",
        "signing_date", "period_open_year", "period_label", "period_era", "days_from_period_open",
        "first_playable_season", "signing_club_id", "signing_club_name", "signing_org_id", "signing_org",
        "transaction_id", "transaction_description", "n_sfa_records", "n_pre_signing_showcase_records",
        "mlb_debut_date",
        "retrieved_at",
    ]
    out = out[keep_cols].sort_values(["signing_date", "mlbam_id"]).reset_index(drop=True)
    out["source"] = "MLB Stats API transaction log"
    audit = pd.DataFrame(audit_rows)
    out.to_parquet(INTERIM / "signings_scope.parquet", index=False)
    audit.to_csv(PROCESSED / "scope_filter_audit.csv", index=False)
    return out, audit


if __name__ == "__main__":
    s, a = build_signings()
    print(a.to_string(index=False))
    print(s.groupby("period_label").size().to_string())
