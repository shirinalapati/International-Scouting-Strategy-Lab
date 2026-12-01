"""Module A: international market activity (reported signings, organizations, timing, bonuses).

All counts are *recorded signings in the MLB transaction log* within the defined scope; they are
not claims about the size of the available talent pool. Concentration measures describe observed
acquisition activity, not scouting competition or bidding pressure.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from research.analysis.stats_utils import hhi
from research.common.config import ROOT
from research.common.teams import org_abbreviation


def market_cube(a: pd.DataFrame) -> pd.DataFrame:
    """Counts by period x market x organization x position group (drives the app's filters)."""
    c = (
        a.groupby(["period_open_year", "market", "signing_org_id", "position_group"], dropna=False)
        .agg(signings=("mlbam_id", "size"), disclosed=("reported_bonus_usd", "count"))
        .reset_index()
    )
    c["org"] = c.signing_org_id.map(lambda x: org_abbreviation(x) if pd.notna(x) else "UNK")
    c["position_group"] = c.position_group.fillna("Unknown")
    return c.drop(columns=["signing_org_id"])


def market_summary(a: pd.DataFrame) -> pd.DataFrame:
    rows = []
    total = len(a)
    early = a[a.period_open_year.between(2015, 2017)]
    late = a[a.period_open_year.between(2024, 2026)]
    for m, g in a.groupby("market"):
        org_counts = g.signing_org_id.value_counts()
        rows.append({
            "market": m,
            "signings": len(g),
            "share": len(g) / total,
            "share_2015_17": (early.market == m).mean(),
            "share_2024_26": (late.market == m).mean(),
            "organizations": int(org_counts.size),
            "org_hhi": hhi(org_counts.values),
            "top3_org_share": float(org_counts.head(3).sum() / org_counts.sum()),
            "pitcher_share": float((g.position_group == "Pitcher").mean()),
            "median_signing_age": float(g.signing_age.median()),
            "disclosed_bonuses": int(g.reported_bonus_usd.notna().sum()),
        })
    return pd.DataFrame(rows).sort_values("signings", ascending=False)


def null_benchmarks(n_signings: int, n_orgs: int = 30, reps: int = 2000, seed: int = 0) -> tuple[float, float]:
    """Expected org HHI and top-three share if n signings were spread at random across 30 clubs.

    Small markets look concentrated mechanically; comparing against these benchmarks separates
    genuine concentration from small-sample concentration.
    """
    rng = np.random.default_rng(seed)
    hh, top3 = [], []
    for _ in range(reps):
        counts = np.bincount(rng.integers(0, n_orgs, n_signings), minlength=n_orgs)
        hh.append(hhi(counts))
        top3.append(np.sort(counts)[-3:].sum() / max(n_signings, 1))
    return float(np.mean(hh)), float(np.mean(top3))


def concentration_table(a: pd.DataFrame) -> pd.DataFrame:
    s = market_summary(a)
    bench = [null_benchmarks(int(n)) for n in s.signings]
    s["hhi_random_benchmark"] = [b[0] for b in bench]
    s["top3_random_benchmark"] = [b[1] for b in bench]
    s["hhi_excess"] = s.org_hhi - s.hhi_random_benchmark
    s["top3_excess"] = s.top3_org_share - s.top3_random_benchmark
    return s


def timing_summary(a: pd.DataFrame) -> dict:
    """Signing-date timing. Transaction dates record when a signing was completed, not when a
    player was first evaluated or when any private agreement may have been reached.

    Group comparisons use only periods with complete $300K+ lists (2018-19 onward) so that
    "no reported bonus" means the same thing in every compared period.
    """
    t = a.copy()
    t["group"] = np.select(
        [t.ranked_at_signing, t.reported_bonus_usd.notna()],
        ["Ranked Top 30/50", "Reported $300K+ (unranked)"],
        default="Bonus not reported",
    )
    by_period = (
        t.groupby(["period_open_year", "period_label", "period_era"])
        .agg(signings=("mlbam_id", "size"), opening_day_share=("opening_day", "mean"),
             first_30_days_share=("days_from_period_open", lambda d: (d <= 30).mean()))
        .reset_index()
    )
    t = t[t.threshold_list_period]
    by_group = (
        t.groupby("group")
        .agg(signings=("mlbam_id", "size"), opening_day_share=("opening_day", "mean"),
             first_30_days_share=("days_from_period_open", lambda d: (d <= 30).mean()))
        .reset_index()
    )
    checkpoints = [0, 7, 30, 60, 90, 120, 180, 240, 300, 334]
    curves = []
    for grp, g in t.groupby("group"):
        for d in checkpoints:
            curves.append({"group": grp, "day": d, "share_signed": float((g.days_from_period_open <= d).mean())})
    return {"by_period": by_period, "by_group": by_group, "curve": pd.DataFrame(curves)}


def bonus_distribution(a: pd.DataFrame) -> dict:
    d = a[a.reported_bonus_usd.notna()].copy()

    def q(g):
        v = g.reported_bonus_usd
        return pd.Series({"n": len(v), "median": v.median(), "p25": v.quantile(0.25), "p75": v.quantile(0.75),
                          "p10": v.quantile(0.10), "p90": v.quantile(0.90), "max": v.max(), "total": v.sum()})

    by_period_ranked = d[d.ranked_at_signing].groupby("period_open_year").apply(q, include_groups=False).reset_index()
    thr = d[d.threshold_list_period]
    by_period_all = thr.groupby("period_open_year").apply(q, include_groups=False).reset_index()
    by_market = thr.groupby("market").apply(q, include_groups=False).reset_index().sort_values("n", ascending=False)
    by_position = thr.groupby("position_group").apply(q, include_groups=False).reset_index()
    pools = pd.read_csv(ROOT / "config" / "bonus_pools.csv")
    pool_tot = pools.groupby("period_open_year").initial_pool_usd.sum().rename("league_initial_pools")
    doc = thr.groupby("period_open_year").reported_bonus_usd.sum().rename("documented_bonuses")
    top = d[d.ranked_at_signing & d.threshold_list_period].groupby("period_open_year").reported_bonus_usd.sum().rename("ranked_bonuses")
    pool_share = pd.concat([pool_tot, doc, top], axis=1).dropna(subset=["league_initial_pools"]).reset_index()
    pool_share["documented_share_of_pools"] = pool_share.documented_bonuses / pool_share.league_initial_pools
    pool_share["ranked_share_of_pools"] = pool_share.ranked_bonuses / pool_share.league_initial_pools
    # Per organization: documented commitments as a share of the club's initial pool (lower bound;
    # initial pools exclude traded money, so values above 100% are possible after trades).
    org_doc = thr.groupby(["period_open_year", "signing_org_id"]).reported_bonus_usd.sum().reset_index()
    org_doc = org_doc.merge(pools, left_on=["period_open_year", "signing_org_id"], right_on=["period_open_year", "org_id"], how="right")
    org_doc["reported_bonus_usd"] = org_doc.reported_bonus_usd.fillna(0.0)
    org_doc["documented_share_of_initial_pool"] = np.where(
        org_doc.initial_pool_usd > 0, org_doc.reported_bonus_usd / org_doc.initial_pool_usd, np.nan)
    return {"by_period_ranked": by_period_ranked, "by_period_all": by_period_all, "by_market": by_market,
            "by_position": by_position, "pool_share": pool_share, "org_pool_share": org_doc}
