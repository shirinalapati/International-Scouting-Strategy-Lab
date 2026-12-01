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


def tier_outcomes(a: pd.DataFrame, cal: bool = False) -> pd.DataFrame:
    """Milestone rates by reported-bonus tier. Groups below the minimum size are flagged and not
    shown separately in the application (same rule as every other comparison)."""
    min_n = load_config()["analysis"]["min_group_size"]
    sfx = "_cal" if cal else ""
    a = add_tier(a)
    rows = []
    order = [t[2] for t in TIERS] + [NOT_REPORTED]
    for key, w in OUTCOME_WINDOWS.items():
        # Same players under both conventions (complete playable-season windows).
        e = a[a.period_open_year.isin(w["periods"]) & (a[f"eligible_{w['horizon']}"] == True)]  # noqa: E712
        col = f"reached_{w['milestone']}_by_{w['horizon']}{sfx}"
        for g in order:
            d = e[e.bonus_group == g]
            k, n = float(d[col].sum()), int(d[col].notna().sum())
            lo, hi = wilson(k, n) if n else (np.nan, np.nan)
            rows.append({"outcome": key, "bonus_group": g, "events": int(k), "n": n,
                         "rate": k / n if n else np.nan, "ci_low": lo, "ci_high": hi, "suppressed": n < min_n,
                         "median_bonus": float(d.reported_bonus_usd.median()) if d.reported_bonus_usd.notna().any() else None,
                         "periods": ", ".join(sorted(e.period_label.unique())), "convention": "calendar" if cal else "playable"})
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


def _share_split(d: pd.DataFrame, flag: pd.Series, pt_col: str, reps: int, seed: int) -> dict:
    """Signings, MLB players and MLB playing time for a flagged group vs. the rest, with a bootstrap
    interval for the flagged group's playing-time share and a remove-the-top-five check on BOTH groups."""
    flag = flag.astype(bool).values
    pt = d[pt_col].values.astype(float)
    total = pt.sum()
    share = pt[flag].sum() / total if total > 0 else np.nan
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(reps):
        i = rng.integers(0, len(d), len(d))
        t = pt[i].sum()
        boots.append(pt[i][flag[i]].sum() / t if t > 0 else np.nan)
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])

    def without_top5(mask):
        vals = np.sort(pt[mask])[::-1]
        removed = vals[:5].sum()
        rest_total = total - removed
        grp = pt[flag].sum() - (removed if mask is flag else 0)
        return grp / rest_total if rest_total > 0 else np.nan

    return {
        "signings": int(len(d)), "flagged_signings": int(flag.sum()), "flagged_share_signings": float(flag.mean()),
        "mlb_players": int((pt > 0).sum()), "flagged_mlb_players": int((pt[flag] > 0).sum()),
        "total_playing_time": float(total), "flagged_share_playing_time": float(share),
        "flagged_share_ci_low": float(lo), "flagged_share_ci_high": float(hi),
        "flagged_share_without_its_top5": float(without_top5(flag)),
        "flagged_share_without_others_top5": float(without_top5(~flag)),
    }


def playing_time_sources(a: pd.DataFrame, reps: int = 2000, seed: int = 0) -> dict:
    """Who produced MLB playing time, with definitions held constant.

    (1) Ranked Top 30/50 prospects vs. all other signings, classes 2015-16 to 2018-19 (ranking is
        defined the same way every year), playing time inside each player's seven-season window.
    (2) Reported bonus (ranked or on the $300K+ list) vs. no reported bonus, 2018-19 class only (the
        only class with complete $300K+ lists and seven completed seasons).
    Playing time = MLB plate appearances + batters faced, a proxy for contribution, not value.
    """
    out = {}
    for cal in (False, True):
        sfx = "_cal" if cal else ""
        e = a[a.period_open_year.isin([2015, 2016, 2017, 2018]) & (a["eligible_7"] == True)]  # noqa: E712
        out[f"ranked_2015_18{sfx}"] = _share_split(e, e.ranked_at_signing, f"mlb_pt_within_7{sfx}", reps, seed)
        c = a[(a.period_open_year == 2018) & (a["eligible_7"] == True)]  # noqa: E712
        out[f"reported_2018{sfx}"] = _share_split(c, c.reported_bonus_usd.notna(), f"mlb_pt_within_7{sfx}", reps, seed)
    return out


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
