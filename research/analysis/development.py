"""Module B: player development outcomes after signing.

Every rate uses a fixed follow-up window (playable seasons after signing) and only players whose
window has been fully observed. Players in later cohorts are "follow-up incomplete", not failures.
Comparisons are associations, not causal effects of markets, organizations or bonuses.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from research.analysis.stats_utils import (beta_binomial_eb, discrete_cif, posterior_interval,
                                           proportion_table, shrink, wilson)
from research.common.config import load_config
from research.common.teams import org_abbreviation

MILESTONE_LABELS = {
    "full_season": "Single-A (full-season)",
    "high_a": "High-A",
    "aa": "Double-A",
    "aaa": "Triple-A",
    "mlb": "MLB",
}


def sfx(cal: bool) -> str:
    """Column suffix: '' = playable seasons (2020 skipped); '_cal' = calendar seasons (2020 counted)."""
    return "_cal" if cal else ""


def convention(cal: bool) -> str:
    return "calendar" if cal else "playable"


def eligible(a: pd.DataFrame, h: int, cal: bool = False) -> pd.DataFrame:
    """Players whose H-season window is complete under the playable-season convention.

    The same players are used for both conventions (anyone complete under playable seasons is also
    complete under calendar seasons), so switching conventions changes only which season closes
    each player's window, never the denominator.
    """
    del cal
    return a[a[f"eligible_{h}"] == True]  # noqa: E712


def spans_2020_share(e: pd.DataFrame, h: int) -> float:
    """Share of players whose follow-up window includes the cancelled 2020 season (calendar view)."""
    end = e[f"horizon_{h}_cal_season"]
    start = end - h + 1
    return float(((start <= 2020) & (end >= 2020)).mean()) if len(e) else np.nan


def funnel(a: pd.DataFrame, h: int, cal: bool = False) -> pd.DataFrame:
    e = eligible(a, h, cal)
    rows = []
    for key, label in MILESTONE_LABELS.items():
        col = f"reached_{key}_by_{h}{sfx(cal)}"
        k, n = float(e[col].sum()), int(e[col].notna().sum())
        lo, hi = wilson(k, n)
        rows.append({"horizon": h, "milestone": key, "label": label, "events": int(k), "n": n,
                     "rate": k / n if n else np.nan, "ci_low": lo, "ci_high": hi,
                     "cohorts": ", ".join(sorted(e.period_label.unique(), key=lambda x: x)),
                     "convention": convention(cal), "median_age_end": float(e[f"age_end_{h}{sfx(cal)}"].median()),
                     "share_spanning_2020": spans_2020_share(e, h)})
    return pd.DataFrame(rows)


def by_cohort(a: pd.DataFrame, milestone: str, h: int, cal: bool = False) -> pd.DataFrame:
    e = eligible(a, h, cal)
    t = proportion_table(e, ["period_open_year", "period_label"], f"reached_{milestone}_by_{h}{sfx(cal)}")
    keys = ["period_open_year", "period_label"]
    ages = e.groupby(keys)[f"age_end_{h}{sfx(cal)}"].median().rename("median_age_end").reset_index()
    spans = e.groupby(keys).apply(lambda g: spans_2020_share(g, h), include_groups=False).rename("share_spanning_2020").reset_index()
    t = t.merge(ages, on=keys).merge(spans, on=keys)
    t["milestone"], t["horizon"], t["convention"] = milestone, h, convention(cal)
    return t


def by_group(a: pd.DataFrame, group: str, milestone: str, h: int, min_n: int | None = None, cal: bool = False) -> pd.DataFrame:
    cfg = load_config()
    min_n = cfg["analysis"]["min_group_size"] if min_n is None else min_n
    e = eligible(a, h, cal)
    t = proportion_table(e, group, f"reached_{milestone}_by_{h}{sfx(cal)}", min_n=min_n)
    t["milestone"], t["horizon"], t["group_var"], t["convention"] = milestone, h, group, convention(cal)
    return t


def partial_pooling(a: pd.DataFrame, group: str, milestone: str, h: int, cal: bool = False) -> pd.DataFrame:
    """Beta-binomial empirical-Bayes estimates: small groups are pulled toward the overall rate."""
    e = eligible(a, h, cal)
    col = f"reached_{milestone}_by_{h}{sfx(cal)}"
    t = e.dropna(subset=[col]).groupby(group)[col].agg(["sum", "count"]).rename(columns={"sum": "events", "count": "n"})
    alpha, beta = beta_binomial_eb(t.events.values, t.n.values)
    t["raw_rate"] = t.events / t.n
    t["pooled_rate"] = shrink(t.events, t.n, alpha, beta)
    lo, hi = posterior_interval(t.events, t.n, alpha, beta)
    t["pooled_low"], t["pooled_high"] = lo, hi
    overall = t.events.sum() / t.n.sum()
    t["interval_excludes_overall"] = (t.pooled_low > overall) | (t.pooled_high < overall)
    t["prior_alpha"], t["prior_beta"], t["overall_rate"] = alpha, beta, overall
    return t.reset_index()


def cumulative_incidence(a: pd.DataFrame, milestone: str, group: str | None = None, max_k: int = 10) -> pd.DataFrame:
    """Discrete-time cumulative incidence with leaving affiliated ball as a competing event."""
    out = []
    groups = [("All recorded signings", a)] if group is None else list(a.groupby(group))
    for g, d in groups:
        cif = discrete_cif(d[f"k_{milestone}"].values, d.k_exit.values, d.k_censor.values, max_k)
        cif["group"] = g
        cif["milestone"] = milestone
        cif["n"] = len(d)
        out.append(cif)
    return pd.concat(out, ignore_index=True)


def association_model(a: pd.DataFrame, milestone: str = "aa", h: int = 5) -> pd.DataFrame:
    """Multivariable logistic regression (associations, not causal effects).

    Odds ratios for signing-time characteristics, adjusting for one another and for cohort.
    Small markets are pooled into 'Other' so every coefficient rests on at least 100 players.
    """
    e = eligible(a, h).copy()
    col = f"reached_{milestone}_by_{h}"
    e = e.dropna(subset=[col])
    e["y"] = e[col].astype(int)
    big = e.market.value_counts()
    e["market_m"] = np.where(e.market.map(big) >= 100, e.market, "Other")
    e["position_m"] = e.position_group.fillna("Position player").replace({"Two-way": "Position player"})
    # Prominence from ranking status, then bonus disclosure (unranked $300K+ deals are reported only
    # from 2018-19, so that coefficient rests on those classes; class fixed effects absorb level shifts).
    e["acq"] = e.acquisition_group
    formula = ("y ~ C(age_group, Treatment('16')) + C(position_m, Treatment('Position player'))"
               " + C(market_m, Treatment('Dominican Republic')) + C(acq, Treatment('No reported bonus'))"
               " + C(period_open_year)")
    model = smf.logit(formula, data=e).fit(disp=False, maxiter=200)
    ci = model.conf_int()
    res = pd.DataFrame({"term": model.params.index, "odds_ratio": np.exp(model.params.values),
                        "ci_low": np.exp(ci[0].values), "ci_high": np.exp(ci[1].values), "p_value": model.pvalues.values})
    res = res[~res.term.str.startswith("C(period_open_year)") & (res.term != "Intercept")]
    res["n"] = int(model.nobs)
    res["milestone"], res["horizon"] = milestone, h
    return res


def org_variation(a: pd.DataFrame, milestone: str, h: int) -> pd.DataFrame:
    t = partial_pooling(a, "signing_org_id", milestone, h)
    t["org"] = t.signing_org_id.map(org_abbreviation)
    return t
