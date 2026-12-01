"""Small, dependency-light statistical helpers used across the analyses."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import optimize, special, stats


def wilson(k: float, n: float, level: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (well behaved for small n and rare events)."""
    if n <= 0:
        return (np.nan, np.nan)
    z = stats.norm.ppf(0.5 + level / 2)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def proportion_table(df: pd.DataFrame, group: str | list[str], outcome: str, level: float = 0.95,
                     min_n: int = 0) -> pd.DataFrame:
    """Rate, Wilson CI and denominator by group. Rows with n < min_n are flagged as suppressed."""
    g = df.dropna(subset=[outcome]).groupby(group)[outcome]
    t = g.agg(["sum", "count"]).rename(columns={"sum": "events", "count": "n"}).reset_index()
    t["rate"] = t.events / t.n
    ci = [wilson(k, n, level) for k, n in zip(t.events, t.n)]
    t["ci_low"] = [c[0] for c in ci]
    t["ci_high"] = [c[1] for c in ci]
    t["suppressed"] = t.n < min_n
    return t


def bootstrap_ci(values: np.ndarray, func, reps: int = 2000, level: float = 0.95, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    values = np.asarray(values)
    if len(values) == 0:
        return (np.nan, np.nan)
    boots = [func(values[rng.integers(0, len(values), len(values))]) for _ in range(reps)]
    lo, hi = np.nanpercentile(boots, [(1 - level) / 2 * 100, (1 + level) / 2 * 100])
    return float(lo), float(hi)


def beta_binomial_eb(events: np.ndarray, n: np.ndarray) -> tuple[float, float]:
    """Fit a beta prior (alpha, beta) to grouped binomial data by marginal maximum likelihood.

    Used for partial pooling: each group's posterior mean (events + alpha) / (n + alpha + beta)
    shrinks small groups toward the overall rate, which avoids unstable rankings of small groups.
    """
    events = np.asarray(events, float)
    n = np.asarray(n, float)

    def nll(params):
        a, b = np.exp(params)
        return -np.sum(special.betaln(events + a, n - events + b) - special.betaln(a, b))

    p0 = max(events.sum() / n.sum(), 1e-3)
    res = optimize.minimize(nll, x0=np.log([p0 * 20, (1 - p0) * 20]), method="Nelder-Mead",
                            options={"xatol": 1e-6, "fatol": 1e-8, "maxiter": 4000})
    a, b = np.exp(res.x)
    return float(a), float(b)


def shrink(events, n, a: float, b: float) -> np.ndarray:
    return (np.asarray(events, float) + a) / (np.asarray(n, float) + a + b)


def posterior_interval(events, n, a: float, b: float, level: float = 0.95):
    lo = stats.beta.ppf((1 - level) / 2, np.asarray(events) + a, np.asarray(n) - np.asarray(events) + b)
    hi = stats.beta.ppf((1 + level) / 2, np.asarray(events) + a, np.asarray(n) - np.asarray(events) + b)
    return lo, hi


def hhi(shares: np.ndarray) -> float:
    """Herfindahl-Hirschman index on a 0-10,000 scale from shares that sum to 1."""
    s = np.asarray(shares, float)
    s = s[s > 0]
    return float(np.sum((s / s.sum()) ** 2) * 10000)


def discrete_cif(event_k: np.ndarray, exit_k: np.ndarray, censor_k: np.ndarray, max_k: int) -> pd.DataFrame:
    """Discrete-time cumulative incidence of a milestone with a competing exit (Aalen-Johansen).

    For each player: ``event_k`` = playable-season index in which the milestone was reached (NaN if
    not reached); ``exit_k`` = first season index in which the player was absent from affiliated
    ball for good (NaN if still in the pathway); ``censor_k`` = last observed season index.
    A player is at risk in season j if he has not reached the milestone or exited before j and is
    still under observation in season j.
    """
    event_k = np.asarray(event_k, float)
    exit_k = np.asarray(exit_k, float)
    censor_k = np.asarray(censor_k, float)
    surv = 1.0
    cif = 0.0
    rows = []
    for j in range(1, max_k + 1):
        reached_before = event_k < j
        exited_before = exit_k <= j - 1
        observed = censor_k >= j
        at_risk = ~reached_before & ~exited_before & observed
        n = at_risk.sum()
        d = (at_risk & (event_k == j)).sum()
        e = (at_risk & (exit_k == j) & ~(event_k == j)).sum()
        if n > 0:
            cif += surv * d / n
            surv *= 1 - (d + e) / n
        rows.append({"season_index": j, "at_risk": int(n), "events": int(d), "exits": int(e), "cumulative_incidence": cif})
    return pd.DataFrame(rows)
