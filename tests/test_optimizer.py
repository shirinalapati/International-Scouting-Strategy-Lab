"""Optimization tests: feasibility, bounds, optimality and robustness machinery."""

import numpy as np
import pytest

from research.optimization.allocator import (Market, brute_force, exact_dp, monte_carlo, optimize, optimize_fast,
                                             proportional, sensitivity, strategies, total_value)

COVS = ["Limited", "Moderate", "Extensive"]
UNCS = ["Low", "Medium", "High"]


def random_problem(rng, m_lo=2, m_hi=5, b_lo=5, b_hi=30, pool_hi=80):
    M = int(rng.integers(m_lo, m_hi))
    ms = [Market(f"M{i}", float(rng.uniform(5, pool_hi)), COVS[rng.integers(0, 3)], UNCS[rng.integers(0, 3)],
                 float(rng.choice([1.0, 1.1, 1.25, 1.3, 1.5, 2.0]))) for i in range(M)]
    return ms, float(rng.integers(b_lo, b_hi)), float(rng.uniform(1, 6)), float(rng.uniform(0, 2))


@pytest.fixture
def base():
    return [Market("A", 400, "Extensive", "Low", 1.0), Market("B", 300, "Moderate", "Low", 1.3),
            Market("C", 40, "Limited", "Medium", 1.1), Market("D", 15, "Limited", "High", 2.0)]


def spent(ms, days):
    return sum(m.cost * d for m, d in zip(ms, days))


def test_exact_solver_matches_exhaustive_enumeration():
    rng = np.random.default_rng(7)
    for _ in range(150):
        ms, B, r, beta = random_problem(rng)
        o = optimize(ms, B, r, beta)
        _, best = brute_force(ms, B, r, beta)
        assert total_value(ms, o.days, r, beta) == pytest.approx(best, rel=1e-9, abs=1e-9)


def test_fast_solver_close_to_exact_at_realistic_sizes():
    rng = np.random.default_rng(11)
    gaps = []
    for _ in range(40):
        ms, B, r, beta = random_problem(rng, 4, 8, 50, 301, 400)
        f = optimize_fast(ms, B, r, beta)
        _, best = exact_dp(ms, B, r, beta)
        gaps.append((best - total_value(ms, f.days, r, beta)) / best)
    assert max(gaps) < 0.02 and np.mean(gaps) < 0.002


def test_budget_bounds_and_nonnegativity(base):
    for alloc in strategies(base, 250, 4.0, 1.0).values():
        assert alloc.feasible
        assert spent(base, alloc.days) <= 250 + 1e-9
        assert all(d >= 0 for d in alloc.days)
    bounded = [Market("A", 400, "Extensive", "Low", 1.0, lo=20, hi=40), Market("B", 300, "Moderate", "Low", 1.3, lo=0, hi=60),
               Market("C", 40, "Limited", "Medium", 1.1, lo=5, hi=10)]
    for alloc in (optimize(bounded, 200, 4, 1), optimize_fast(bounded, 200, 4, 1), proportional(bounded, [1, 1, 1], 200)):
        assert all(m.lo <= d <= m.hi for m, d in zip(bounded, alloc.days))
        assert spent(bounded, alloc.days) <= 200 + 1e-9


def test_infeasible_minimums_are_reported():
    ms = [Market("A", 100, "Limited", "Low", 1.0, lo=80), Market("B", 100, "Limited", "Low", 1.0, lo=50)]
    for alloc in (optimize(ms, 100, 4, 1), optimize_fast(ms, 100, 4, 1), proportional(ms, [1, 1], 100)):
        assert not alloc.feasible and "exceed" in alloc.message


def test_identical_markets_are_treated_identically():
    ms = [Market(f"M{i}", 120, "Moderate", "Medium", 1.2) for i in range(4)]
    days = optimize(ms, 241, 4, 1).days
    assert max(days) - min(days) <= 1


def test_value_never_decreases_with_budget(base):
    vals = [total_value(base, optimize(base, B, 4.0, 1.0).days, 4.0, 1.0) for B in range(0, 401, 25)]
    assert all(b >= a - 1e-9 for a, b in zip(vals, vals[1:]))


def test_optimized_scenario_weakly_dominates_rules_under_same_objective(base):
    st = strategies(base, 300, 4.0, 1.0)
    opt = total_value(base, st["Optimized Scenario"].days, 4.0, 1.0)
    for k, v in st.items():
        assert total_value(base, v.days, 4.0, 1.0) <= opt + 1e-9, k


def test_monte_carlo_reproducible_and_sensible(base):
    a = monte_carlo(base, 300, 4.0, 1.0, draws=200, seed=3)
    b = monte_carlo(base, 300, 4.0, 1.0, draws=200, seed=3)
    assert a == b
    assert a["robustness_label"] in {"Stable", "Moderately sensitive", "Highly sensitive"}
    assert all(lo <= mid <= hi for lo, mid, hi in zip(a["allocation_p10"], a["allocation_p50"], a["allocation_p90"]))
    assert a["strategy_mean_regret"]["Optimized Scenario"] <= min(a["strategy_mean_regret"].values()) + 1e-9


def test_sensitivity_reports_moves(base):
    rows = sensitivity(base, 300, 4.0, 1.0)
    assert rows and all(r["days_moved"] >= 0 for r in rows)
    assert rows == sorted(rows, key=lambda r: -r["days_moved"])
    # The overall pool size is always tested (it is usually the most influential assumption).
    assert {"all prospect pools half as large", "all prospect pools twice as large"} <= {r["change"] for r in rows}


def test_extreme_inputs_do_not_break():
    ms = [Market("A", 1, "Extensive", "Low", 0.05), Market("B", 5000, "Limited", "High", 5.0)]
    for B in (0, 1, 10_000):
        o = optimize_fast(ms, B, 20, 2)
        assert o.feasible and spent(ms, o.days) <= B + 1e-9
    assert optimize(ms, 0, 4, 1).days == [0, 0]
