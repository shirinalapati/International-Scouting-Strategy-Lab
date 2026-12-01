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


def eligible(a: pd.DataFrame, h: int) -> pd.DataFrame:
    return a[a[f"eligible_{h}"] == True]  # noqa: E712


def funnel(a: pd.DataFrame, h: int) -> pd.DataFrame:
    e = eligible(a, h)
    rows = []
    for key, label in MILESTONE_LABELS.items():
        col = f"reached_{key}_by_{h}"
        k, n = float(e[col].sum()), int(e[col].notna().sum())
        lo, hi = wilson(k, n)
        rows.append({"horizon": h, "milestone": key, "label": label, "events": int(k), "n": n,
                     "rate": k / n if n else np.nan, "ci_low": lo, "ci_high": hi,
                     "cohorts": ", ".join(sorted(e.period_label.unique(), key=lambda x: x))})
    return pd.DataFrame(rows)


def by_cohort(a: pd.DataFrame, milestone: str, h: int) -> pd.DataFrame:
    e = eligible(a, h)
    t = proportion_table(e, ["period_open_year", "period_label"], f"reached_{milestone}_by_{h}")
    t["milestone"], t["horizon"] = milestone, h
    return t


def by_group(a: pd.DataFrame, group: str, milestone: str, h: int, min_n: int | None = None) -> pd.DataFrame:
    cfg = load_config()
    min_n = cfg["analysis"]["min_group_size"] if min_n is None else min_n
    e = eligible(a, h)
    t = proportion_table(e, group, f"reached_{milestone}_by_{h}", min_n=min_n)
    t["milestone"], t["horizon"], t["group_var"] = milestone, h, group
    return t


def partial_pooling(a: pd.DataFrame, group: str, milestone: str, h: int) -> pd.DataFrame:
    """Beta-binomial empirical-Bayes estimates: small groups are pulled toward the overall rate."""
    e = eligible(a, h)
    col = f"reached_{milestone}_by_{h}"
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
    e["acq"] = e.acquisition_group.replace({"Ranked, bonus not reported": "Ranked, bonus reported"})
    e["acq"] = np.where(e.acq.str.startswith("Ranked"), "Ranked Top 30/50",
                        np.where(e.reported_bonus_usd.notna(), "Reported $300K+ (unranked)", "Bonus not reported"))
    formula = ("y ~ C(age_group, Treatment('16')) + C(position_m, Treatment('Position player'))"
               " + C(market_m, Treatment('Dominican Republic')) + C(acq, Treatment('Bonus not reported'))"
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
