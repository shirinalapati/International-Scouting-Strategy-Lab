"""Default planner scenario and its documented link to the historical record.

Every default below is a HYPOTHETICAL assumption, chosen to make the planner useful without
configuration. Where a default is informed by public data, the relationship is stated:

* Prospect pool: proportional to each market's share of recorded signings in the 2020-21 to 2026
  periods, scaled so the seven markets sum to 1,000 evaluation-worthy prospects per period. Recorded
  signings measure where clubs signed players, not how much talent exists; this is only a starting
  point for the user's own estimate.
* Uncertainty: set from how thin the public record is (average recorded signings per period):
  >= 150 -> Low, 15-149 -> Medium, < 15 -> High.
* Existing coverage, cost per scout-day, budget and evaluations per scout-day are purely
  hypothetical (an organization with an established Dominican academy and moderate presence in
  Venezuela and Mexico).
"""

from __future__ import annotations

import pandas as pd

from research.optimization.allocator import Market

PLANNER_MARKETS = ["Dominican Republic", "Venezuela", "Mexico", "Colombia", "Panama", "Other Caribbean", "Asia-Pacific"]
DEFAULT_COVERAGE = {"Dominican Republic": "Extensive", "Venezuela": "Moderate", "Mexico": "Moderate",
                    "Colombia": "Limited", "Panama": "Limited", "Other Caribbean": "Limited", "Asia-Pacific": "Limited"}
DEFAULT_COST = {"Dominican Republic": 1.0, "Venezuela": 1.3, "Mexico": 1.1, "Colombia": 1.1, "Panama": 1.1,
                "Other Caribbean": 1.25, "Asia-Pacific": 2.0}
DEFAULT_BUDGET = 300
DEFAULT_R = 4.0       # prospects evaluated per scout-day
DEFAULT_BETA = 1.0    # weight on learning about less-understood markets
POOL_TOTAL = 1000


def default_scenario(a: pd.DataFrame) -> dict:
    recent = a[a.period_open_year >= 2021]
    n_periods = recent.period_open_year.nunique()
    counts = recent.market.value_counts().reindex(PLANNER_MARKETS).fillna(0)
    per_period = counts / n_periods
    shares = counts / counts.sum()
    markets = []
    context = []
    for name in PLANNER_MARKETS:
        pool = round(float(shares[name] * POOL_TOTAL), 1)
        pp = float(per_period[name])
        unc = "Low" if pp >= 150 else ("Medium" if pp >= 15 else "High")
        markets.append(Market(name, max(pool, 1.0), DEFAULT_COVERAGE[name], unc, DEFAULT_COST[name]))
        context.append({"market": name, "recorded_signings_2021_26": int(counts[name]),
                        "per_period": round(pp, 1), "share_2021_26": float(shares[name])})
    return {"markets": markets, "budget": DEFAULT_BUDGET, "r": DEFAULT_R, "beta": DEFAULT_BETA,
            "context": context, "n_periods": int(n_periods)}
