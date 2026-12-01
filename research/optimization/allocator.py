"""Module E: scouting resource allocation under explicit, hypothetical assumptions.

Model (all inputs are assumptions the user can change; the default pool sizes and uncertainty
levels are derived from public signing records as documented in scenarios.py, which describe
where clubs have signed players, not where talent is; every other default is hypothetical)
-----------------------------------------------------------------------------------------------
The objective counts unseen prospects that get evaluated (weighted by a learning value). It does
not model talent yield, price, signability or timing. The answer depends on the overall size of
the pools relative to scouting capacity (budget x r), which robustness checks vary explicitly.

Market m has an assumed pool of N_m evaluation-worthy prospects. The organization already sees a
share f_m of that pool ("existing coverage"). Each scout-day evaluates r prospects drawn at random
from the pool, so after x additional scout-days the expected share of the *still unseen* part
that gets seen is 1 - exp(-r x / N_m) (a standard random-search coverage model). Each newly seen
prospect is worth v_m = 1 + beta * u_m information-value units, where u_m in {0, 0.5, 1} is the
assumed uncertainty about the market and beta is the decision-maker's preference for learning
about less-understood markets.

    U_m(x) = v_m * N_m * (1 - f_m) * (1 - exp(-r x / N_m))       (diminishing returns)

    maximize  sum_m U_m(x_m)
    subject to sum_m c_m x_m <= B,   L_m <= x_m <= H_m,   x_m integer scout-days

U_m is concave and separable. The displayed allocation is the exact integer optimum found by
dynamic programming over budget units of 0.05 scout-days (costs are rounded to that grid). A fast
greedy rule (next scout-day to the highest marginal value per unit cost, then pairwise exchanges)
is used inside Monte Carlo and sensitivity loops; tests/test_optimizer.py checks the exact solver
against exhaustive enumeration and measures the fast solver's gap. The output is an allocation
of *scouting effort*; it is not a signing budget, a probability of finding an MLB player, WAR,
or a recommendation for any real organization.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, replace

import numpy as np

COVERAGE_LEVELS = {"Limited": 0.2, "Moderate": 0.5, "Extensive": 0.8}
UNCERTAINTY_LEVELS = {"Low": 0.0, "Medium": 0.5, "High": 1.0}
UNCERTAINTY_SIGMA = {"Low": 0.15, "Medium": 0.35, "High": 0.60}
# Uncertainty about the overall size of the pools relative to scouting capacity (common factor).
POOL_SCALE_SIGMA = 0.5


@dataclass(frozen=True)
class Market:
    name: str
    pool: float          # assumed evaluation-worthy prospects per period
    coverage: str        # Limited / Moderate / Extensive
    uncertainty: str     # Low / Medium / High
    cost: float = 1.0    # relative cost of one scout-day
    lo: int = 0
    hi: int | None = None

    @property
    def f(self) -> float:
        return COVERAGE_LEVELS[self.coverage]

    @property
    def u(self) -> float:
        return UNCERTAINTY_LEVELS[self.uncertainty]


def market_value(m: Market, x: float, r: float, beta: float) -> float:
    if m.pool <= 0:
        return 0.0
    v = 1.0 + beta * m.u
    return v * m.pool * (1 - m.f) * (1 - math.exp(-r * x / m.pool))


def total_value(markets: list[Market], x: list[float], r: float, beta: float) -> float:
    return float(sum(market_value(m, xi, r, beta) for m, xi in zip(markets, x)))


def marginal(m: Market, x: int, r: float, beta: float) -> float:
    return market_value(m, x + 1, r, beta) - market_value(m, x, r, beta)


@dataclass
class Allocation:
    days: list[int]
    spent: float
    unallocated: float
    feasible: bool
    message: str = ""


UNITS_PER_DAY = 20  # budget and costs are measured in 0.05 scout-day units


def _cents(v: float) -> int:
    """Budget arithmetic uses integer units of 0.05 scout-days so feasibility checks are exact
    (floating-point sums such as 3 x 1.3 otherwise drift). Costs are rounded to the nearest 0.05."""
    return int(round(v * UNITS_PER_DAY))


def optimize(markets: list[Market], budget: float, r: float, beta: float) -> Allocation:
    """Exact optimum (dynamic programming over integer budget units)."""
    cost = [_cents(m.cost) for m in markets]
    cap = _cents(budget)
    lo_spend = sum(c * m.lo for c, m in zip(cost, markets))
    if lo_spend > cap:
        return Allocation([m.lo for m in markets], lo_spend / UNITS_PER_DAY, (cap - lo_spend) / UNITS_PER_DAY, False,
                          "Minimum allocations exceed the available budget.")
    days, _ = exact_dp(markets, budget, r, beta)
    spent = sum(c * x for c, x in zip(cost, days))
    return Allocation(days, spent / UNITS_PER_DAY, (cap - spent) / UNITS_PER_DAY, True)


def optimize_fast(markets: list[Market], budget: float, r: float, beta: float) -> Allocation:
    """Greedy marginal-value-per-cost allocation followed by exchange polishing.

    Used inside Monte Carlo and sensitivity loops, where thousands of solves are needed. Validated
    against the exact solver in tests (typical gap well below 0.1% of modeled value)."""
    cost = [_cents(m.cost) for m in markets]
    cap = _cents(budget)
    x = [m.lo for m in markets]
    spent = sum(c * m.lo for c, m in zip(cost, markets))
    if spent > cap:
        return Allocation(x, spent / UNITS_PER_DAY, (cap - spent) / UNITS_PER_DAY, False,
                          "Minimum allocations exceed the available budget.")
    x, spent = _greedy_fill(markets, cost, x, spent, cap, r, beta)
    x, spent = _exchange_polish(markets, cost, x, spent, cap, r, beta)
    return Allocation(x, spent / UNITS_PER_DAY, (cap - spent) / UNITS_PER_DAY, True)


def _greedy_fill(markets, cost, x, spent, cap, r, beta):
    x = list(x)
    while True:
        best, best_ratio = None, 0.0
        for i, m in enumerate(markets):
            if m.hi is not None and x[i] >= m.hi:
                continue
            if spent + cost[i] > cap:
                continue
            ratio = marginal(m, x[i], r, beta) / m.cost
            # Deterministic tie-break: lower index wins on exact ties.
            if ratio > best_ratio + 1e-15:
                best, best_ratio = i, ratio
        if best is None:
            return x, spent
        x[best] += 1
        spent += cost[best]


def _exchange_polish(markets, cost, x, spent, cap, r, beta, max_rounds: int = 500):
    """Local improvement for unequal costs: move one or two scout-days out of market i and spend the
    freed budget on up to four days in market j, then refill greedily. Repeats until no move helps.
    With equal costs the greedy solution is already optimal and no move is accepted."""
    x = list(x)
    for _ in range(max_rounds):
        base_val = total_value(markets, x, r, beta)
        best_gain, best_state = 1e-12, None
        for i, mi in enumerate(markets):
            for out in (1, 2):
                if x[i] - out < mi.lo:
                    continue
                for j, mj in enumerate(markets):
                    if i == j:
                        continue
                    free = cap - spent + out * cost[i]
                    kmax = min(4, free // cost[j])
                    for k in range(1, kmax + 1):
                        if mj.hi is not None and x[j] + k > mj.hi:
                            break
                        y = list(x)
                        y[i] -= out
                        y[j] += k
                        s = spent - out * cost[i] + k * cost[j]
                        y, s = _greedy_fill(markets, cost, y, s, cap, r, beta)
                        gain = total_value(markets, y, r, beta) - base_val
                        if gain > best_gain:
                            best_gain, best_state = gain, (y, s)
        if best_state is None:
            break
        x, spent = best_state
    return x, spent


def proportional(markets: list[Market], weights: list[float], budget: float) -> Allocation:
    """Spend the budget in proportion to weights (as scout-days), respecting bounds and costs."""
    n = len(markets)
    lo = np.array([m.lo for m in markets], float)
    hi = np.array([m.hi if m.hi is not None else 1e9 for m in markets], float)
    c = np.array([_cents(m.cost) for m in markets], float) / UNITS_PER_DAY
    w = np.maximum(np.array(weights, float), 0)
    if (c * lo).sum() > budget + 1e-9:
        return Allocation([int(v) for v in lo], float((c * lo).sum()), float(budget - (c * lo).sum()), False,
                          "Minimum allocations exceed the available budget.")
    if w.sum() == 0:
        w = np.ones(n)

    def spend(s):
        return float((c * np.clip(s * w, lo, hi)).sum())

    s_lo, s_hi = 0.0, 1.0
    while spend(s_hi) < budget and s_hi < 1e12:
        s_hi *= 2
    for _ in range(100):
        mid = (s_lo + s_hi) / 2
        if spend(mid) <= budget:
            s_lo = mid
        else:
            s_hi = mid
    cont = np.clip(s_lo * w, lo, hi)
    days = np.floor(cont).astype(int)
    left = budget - float((c * days).sum())
    # Largest-remainder rounding without exceeding the budget or bounds.
    for i in np.argsort(-(cont - days)):
        if days[i] < hi[i] and c[i] <= left + 1e-9:
            days[i] += 1
            left -= c[i]
    return Allocation(days.tolist(), float((c * days).sum()), float(left), True)


def strategies(markets: list[Market], budget: float, r: float, beta: float) -> dict[str, Allocation]:
    """Allocation rules compared in the planner. All are scored with the same objective."""
    eq = proportional(markets, [1.0] * len(markets), budget)
    est = proportional(markets, [m.pool * m.f for m in markets], budget)
    expl = proportional(markets, [m.pool * (1 - m.f) * (0.5 + m.u) for m in markets], budget)
    bal_w = [(a + b) / 2 for a, b in zip(est.days, expl.days)]
    bal = proportional(markets, bal_w, budget)
    return {
        "Equal Allocation": eq,
        "Established Market Emphasis": est,
        "Exploration Emphasis": expl,
        "Balanced Strategy": bal,
        "Optimized Scenario": optimize(markets, budget, r, beta),
    }


def perturb(markets: list[Market], rng: np.random.Generator) -> list[Market]:
    out = []
    levels = list(COVERAGE_LEVELS)
    for m in markets:
        pool = m.pool * float(np.exp(rng.normal(0, UNCERTAINTY_SIGMA[m.uncertainty])))
        # Coverage is uncertain too: occasionally one level higher or lower than assumed.
        idx = levels.index(m.coverage)
        shift = rng.choice([-1, 0, 1], p=[0.15, 0.7, 0.15])
        cov = levels[int(np.clip(idx + shift, 0, len(levels) - 1))]
        cost = max(0.05, round(m.cost * float(np.exp(rng.normal(0, 0.10))) * UNITS_PER_DAY) / UNITS_PER_DAY)
        out.append(replace(m, pool=pool, coverage=cov, cost=cost))
    return out


def monte_carlo(markets: list[Market], budget: float, r: float, beta: float, draws: int = 1000,
                seed: int = 0) -> dict:
    """Robustness of recommendations to plausible errors in the assumptions."""
    rng = np.random.default_rng(seed)
    base = strategies(markets, budget, r, beta)
    base_opt = np.array(base["Optimized Scenario"].days, float)
    opt_days, dist, strat_vals, regrets = [], [], {k: [] for k in base}, {k: [] for k in base}
    for _ in range(draws):
        rr = r * float(np.exp(rng.normal(0, 0.20)))
        # The overall size of the prospect pools relative to scouting capacity is itself uncertain
        # and strongly affects the answer, so every draw also rescales all pools together.
        common = float(np.exp(rng.normal(0, POOL_SCALE_SIGMA)))
        pm = [replace(m, pool=m.pool * common) for m in perturb(markets, rng)]
        best = optimize_fast(pm, budget, rr, beta)
        bd = np.array(best.days, float)
        opt_days.append(bd)
        dist.append(np.abs(bd - base_opt).sum() / (2 * max(budget, 1e-9)))
        best_val = total_value(pm, best.days, rr, beta)
        for k, alloc in base.items():
            val = total_value(pm, alloc.days, rr, beta)
            strat_vals[k].append(val)
            regrets[k].append((best_val - val) / best_val if best_val > 0 else 0.0)
    opt_days = np.array(opt_days)
    dist = np.array(dist)
    med = float(np.median(dist))
    # Under 15% of the budget moving in a typical perturbed scenario = stable; 15-30% = moderately
    # sensitive; over 30% = highly sensitive (same thresholds as the browser implementation).
    label = "Stable" if med < 0.15 else ("Moderately sensitive" if med < 0.30 else "Highly sensitive")
    return {
        "draws": draws,
        "allocation_p10": np.percentile(opt_days, 10, axis=0).tolist(),
        "allocation_p50": np.percentile(opt_days, 50, axis=0).tolist(),
        "allocation_p90": np.percentile(opt_days, 90, axis=0).tolist(),
        "share_above_equal": (opt_days > np.array(base["Equal Allocation"].days)).mean(axis=0).tolist(),
        "median_reallocation_share": med,
        "robustness_label": label,
        "strategy_mean_value": {k: float(np.mean(v)) for k, v in strat_vals.items()},
        "strategy_p10_value": {k: float(np.percentile(v, 10)) for k, v in strat_vals.items()},
        "strategy_mean_regret": {k: float(np.mean(v)) for k, v in regrets.items()},
    }


def sensitivity(markets: list[Market], budget: float, r: float, beta: float) -> list[dict]:
    """One-at-a-time: scout-days that move when one assumption shifts by one notch."""
    base = np.array(optimize_fast(markets, budget, r, beta).days)
    cov_levels, unc_levels = list(COVERAGE_LEVELS), list(UNCERTAINTY_LEVELS)
    rows = []
    # Global scale: every market's pool half as large / twice as large.
    for label, factor in (("all prospect pools half as large", 0.5), ("all prospect pools twice as large", 2.0)):
        alt = [replace(m, pool=m.pool * factor) for m in markets]
        new = np.array(optimize_fast(alt, budget, r, beta).days)
        rows.append({"market": "All markets", "change": label, "days_moved": int(np.abs(new - base).sum() // 2),
                     "own_change": 0})
    for i, m in enumerate(markets):
        variants = {
            "prospect pool -25%": replace(m, pool=m.pool * 0.75),
            "prospect pool +33%": replace(m, pool=m.pool * 4 / 3),
        }
        ci = cov_levels.index(m.coverage)
        if ci > 0:
            variants[f"coverage {cov_levels[ci - 1].lower()}"] = replace(m, coverage=cov_levels[ci - 1])
        if ci < len(cov_levels) - 1:
            variants[f"coverage {cov_levels[ci + 1].lower()}"] = replace(m, coverage=cov_levels[ci + 1])
        ui = unc_levels.index(m.uncertainty)
        if ui > 0:
            variants[f"uncertainty {unc_levels[ui - 1].lower()}"] = replace(m, uncertainty=unc_levels[ui - 1])
        if ui < len(unc_levels) - 1:
            variants[f"uncertainty {unc_levels[ui + 1].lower()}"] = replace(m, uncertainty=unc_levels[ui + 1])
        for label, mv in variants.items():
            alt = list(markets)
            alt[i] = mv
            new = np.array(optimize_fast(alt, budget, r, beta).days)
            rows.append({"market": m.name, "change": label, "days_moved": int(np.abs(new - base).sum() // 2),
                         "own_change": int(new[i] - base[i])})
    return sorted(rows, key=lambda d: -d["days_moved"])


def brute_force(markets: list[Market], budget: float, r: float, beta: float) -> tuple[list[int], float]:
    """Exhaustive search over integer allocations (small problems only; used in tests)."""
    ranges = []
    for m in markets:
        hi = m.hi if m.hi is not None else int(budget / m.cost + 1e-9)
        ranges.append(range(m.lo, min(hi, int(budget / m.cost + 1e-9)) + 1))
    best, best_val = None, -1.0
    cap = _cents(budget)
    for x in itertools.product(*ranges):
        if sum(_cents(m.cost) * xi for m, xi in zip(markets, x)) <= cap:
            v = total_value(markets, list(x), r, beta)
            if v > best_val + 1e-12:
                best, best_val = list(x), v
    return best, best_val


def exact_dp(markets: list[Market], budget: float, r: float, beta: float) -> tuple[list[int], float]:
    """Exact optimum by dynamic programming over integer budget units (validation only).

    Budget is measured in hundredths of a scout-day; complexity is O(M x budget_units x days), which
    is fine for tests at realistic sizes but too slow to run inside interactive Monte Carlo loops.
    """
    cap = _cents(budget)
    neg = -1e18
    best = np.full(cap + 1, neg)
    best[0] = 0.0
    choice = []
    for m in markets:
        c = _cents(m.cost)
        xmax = min(m.hi if m.hi is not None else cap // c, cap // c)
        vals = np.array([market_value(m, x, r, beta) for x in range(xmax + 1)])
        new = np.full(cap + 1, neg)
        arg = np.zeros(cap + 1, dtype=int)
        for x in range(m.lo, xmax + 1):
            shift = x * c
            cand = np.full(cap + 1, neg)
            cand[shift:] = best[: cap + 1 - shift] + vals[x]
            better = cand > new
            new[better] = cand[better]
            arg[better] = x
        best = new
        choice.append(arg)
    b = int(np.argmax(best))
    total = float(best[b])
    days = [0] * len(markets)
    for i in range(len(markets) - 1, -1, -1):
        x = int(choice[i][b])
        days[i] = x
        b -= x * _cents(markets[i].cost)
    return days, total
