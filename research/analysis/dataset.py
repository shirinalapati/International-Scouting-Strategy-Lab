"""Assemble the analytical signing dataset (one row per in-scope international amateur signing)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from research.common.config import INTERIM, PROCESSED, load_config

# Signing periods whose transaction-log coverage is relatively comprehensive (coverage audit).
# Set from the audit: the 2015-16 period's matching debut season (2016) is the first with
# capture >= 0.85, and every later period clears the threshold.
FIRST_COMPREHENSIVE_PERIOD = 2015


def assemble(signings: pd.DataFrame, outcomes: pd.DataFrame) -> pd.DataFrame:
    cfg = load_config()
    df = signings.merge(outcomes.drop(columns=["signing_date", "first_playable_season", "period_open_year"]),
                        on="mlbam_id", how="left", suffixes=("", "_o"))
    df["comprehensive_period"] = df.period_open_year >= FIRST_COMPREHENSIVE_PERIOD
    df["opening_day"] = df.days_from_period_open == 0
    df["signing_age_years"] = np.floor(df.signing_age).astype("Int64")
    df["age_group"] = pd.cut(df.signing_age, [0, 16.999, 17.999, 18.999, 30], labels=["16", "17", "18", "19-22"]).astype(str)
    edges = cfg["bonus"]["tier_edges"]
    labels = cfg["bonus"]["tier_labels"]
    df["bonus_tier"] = pd.cut(df.reported_bonus_usd, edges, labels=labels, right=False).astype(object)
    df.loc[df.reported_bonus_usd.isna(), "bonus_tier"] = None
    # Prominence group from ranking status first, then bonus disclosure. Unranked signings with a
    # reported $300K+ bonus are their own group (they are not ranked prospects).
    df["acquisition_group"] = np.select(
        [df.ranked_at_signing.fillna(False).astype(bool), df.reported_bonus_usd.notna()],
        ["Ranked Top 30/50", "Reported $300K+ (unranked)"],
        default="No reported bonus",
    )
    # Analyses exclude the few records whose player already had affiliated statistics before the
    # recorded signing (a sign the record is not a first signing).
    df["analysis_eligible"] = df.comprehensive_period & ~df.prior_affiliated_stats.fillna(False)
    df.to_parquet(PROCESSED / "signings_analytic.parquet", index=False)
    return df
