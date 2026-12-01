"""Module C: reported acquisition cost and observed development.

Bonus groups compare *reported* bonuses only. Signings without a public figure are a separate
"not reported" group (most are believed to be below $300,000, which is the reporting threshold of
the trackers used from 2018-19 onward, but that is never imputed). Bonus-efficiency figures are
descriptive (reported bonus dollars per observed milestone). They are not returns on investment:
they ignore scouting, development, salary and opportunity costs and the value of trades.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from research.analysis.stats_utils import bootstrap_ci, proportion_table, wilson
from research.common.config import load_config

TIERS = [(300_000, 500_000, "$300K-$499K"), (500_000, 1_000_000, "$500K-$999K"),
         (1_000_000, 2_000_000, "$1M-$1.99M"), (2_000_000, 1e12, "$2M+")]
NOT_REPORTED = "Not reported"

# Outcome windows used for bonus comparisons. AA-in-5 and High-A-in-3 use periods in which the
# trackers listed every reported signing of $300,000 or more (2018-19 onward), so the "not
# reported" group is defined consistently. MLB-in-7 has only the 2015-16 to 2018-19 cohorts;
# before 2018-19 only ranked prospects' bonuses were reported, so its lower tiers are thinner.
OUTCOME_WINDOWS = {
    "high_a_3": {"milestone": "high_a", "horizon": 3, "periods": [2018, 2019, 2021, 2022, 2023, 2024]},
    "aa_5": {"milestone": "aa", "horizon": 5, "periods": [2018, 2019, 2021, 2022]},
    "mlb_7": {"milestone": "mlb", "horizon": 7, "periods": [2015, 2016, 2017, 2018]},
}


def tier_of(amount: float | None) -> str:
    if amount is None or pd.isna(amount):
        return NOT_REPORTED
    for lo, hi, label in TIERS:
        if lo <= amount < hi:
            return label
    return "Below $300K (reported)"


def add_tier(a: pd.DataFrame) -> pd.DataFrame:
    out = a.copy()
    out["bonus_group"] = out.reported_bonus_usd.map(tier_of)
    return out


def tier_outcomes(a: pd.DataFrame) -> pd.DataFrame:
    a = add_tier(a)
    rows = []
    order = [t[2] for t in TIERS] + [NOT_REPORTED]
    for key, w in OUTCOME_WINDOWS.items():
        e = a[a.period_open_year.isin(w["periods"]) & (a[f"eligible_{w['horizon']}"] == True)]  # noqa: E712
        col = f"reached_{w['milestone']}_by_{w['horizon']}"
        for g in order:
            d = e[e.bonus_group == g]
            k, n = float(d[col].sum()), int(d[col].notna().sum())
            lo, hi = wilson(k, n) if n else (np.nan, np.nan)
            rows.append({"outcome": key, "bonus_group": g, "events": int(k), "n": n,
                         "rate": k / n if n else np.nan, "ci_low": lo, "ci_high": hi,
                         "median_bonus": float(d.reported_bonus_usd.median()) if d.reported_bonus_usd.notna().any() else None,
                         "periods": ", ".join(sorted(e.period_label.unique()))})
    return pd.DataFrame(rows)


def bonus_efficiency(a: pd.DataFrame, reps: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Reported bonus dollars per observed milestone, by tier (bootstrap CI over players)."""
    a = add_tier(a)
    rows = []
    for key, w in OUTCOME_WINDOWS.items():
        e = a[a.period_open_year.isin(w["periods"]) & (a[f"eligible_{w['horizon']}"] == True)]  # noqa: E712
        col = f"reached_{w['milestone']}_by_{w['horizon']}"
        for _, _, g in TIERS:
            d = e[(e.bonus_group == g)].dropna(subset=[col])
            if len(d) < 10:
                continue
            arr = np.c_[d.reported_bonus_usd.values, d[col].values.astype(float)]

            def per_event(x):
                ev = x[:, 1].sum()
                return x[:, 0].sum() / ev if ev > 0 else np.nan

            def per_million(x):
                return x[:, 1].sum() / (x[:, 0].sum() / 1e6)

            lo, hi = bootstrap_ci(arr, per_million, reps=reps, seed=seed)
            rows.append({"outcome": key, "bonus_group": g, "n": len(d), "events": int(arr[:, 1].sum()),
                         "total_reported_bonus": float(arr[:, 0].sum()),
                         "bonus_per_milestone": per_event(arr),
                         "milestones_per_million": per_million(arr), "per_million_ci_low": lo,
                         "per_million_ci_high": hi})
    return pd.DataFrame(rows)


def mlb_concentration(a: pd.DataFrame) -> dict:
    """How concentrated observed MLB playing time is, and who produced it (2015-16 to 2018-19)."""
    e = a[a.period_open_year.isin(OUTCOME_WINDOWS["mlb_7"]["periods"])].copy()
    e = add_tier(e)
    mlb = e[e.mlb_playing_time > 0].sort_values("mlb_playing_time", ascending=False)
    total = mlb.mlb_playing_time.sum()
    shares = mlb.mlb_playing_time.cumsum() / total
    top10 = int(np.ceil(len(mlb) * 0.10))
    by_group = e.groupby(np.where(e.reported_bonus_usd.notna(), "Bonus reported", NOT_REPORTED)).agg(
        signings=("mlbam_id", "size"), mlb_players=("highest_level", lambda x: int((x == 7).sum())),
        playing_time=("mlb_playing_time", "sum"))
    by_group["share_of_signings"] = by_group.signings / by_group.signings.sum()
    by_group["share_of_mlb_players"] = by_group.mlb_players / by_group.mlb_players.sum()
    by_group["share_of_playing_time"] = by_group.playing_time / by_group.playing_time.sum()
    # Robustness: share of playing time from the not-reported group after removing its top 5 players.
    nr = mlb[mlb.reported_bonus_usd.isna()]
    rep = mlb[mlb.reported_bonus_usd.notna()]
    loo = (nr.mlb_playing_time.sum() - nr.mlb_playing_time.head(5).sum()) / (
        total - nr.mlb_playing_time.head(5).sum())
    return {
        "cohorts": "2015-16 to 2018-19",
        "signings": int(len(e)),
        "mlb_players": int(len(mlb)),
        "total_playing_time": float(total),
        "top10pct_players": top10,
        "top10pct_share": float(shares.iloc[top10 - 1]) if top10 else None,
        "top20_share": float(shares.iloc[min(19, len(shares) - 1)]),
        "by_group": by_group.reset_index().rename(columns={"index": "group"}),
        "not_reported_share_without_top5": float(loo),
        "reported_top": rep.head(10)[["player_name", "reported_bonus_usd", "mlb_playing_time"]].to_dict("records"),
        "not_reported_top": nr.head(10)[["player_name", "mlb_playing_time"]].to_dict("records"),
    }


def nominal_vs_real(a: pd.DataFrame) -> pd.DataFrame:
    """Sensitivity: tier assignment with bonuses expressed relative to the league's average initial
    pool in the signing period (a cap-relative measure), compared with nominal tiers."""
    from research.common.config import ROOT

    pools = pd.read_csv(ROOT / "config" / "bonus_pools.csv").groupby("period_open_year").initial_pool_usd.mean()
    d = add_tier(a[a.reported_bonus_usd.notna() & a.period_open_year.isin(pools.index)])
    ref = pools.loc[2018]
    d["bonus_2018_pool_terms"] = d.reported_bonus_usd * ref / d.period_open_year.map(pools)
    d["bonus_group_pool_adjusted"] = d.bonus_2018_pool_terms.map(tier_of)
    return pd.crosstab(d.bonus_group, d.bonus_group_pool_adjusted)
