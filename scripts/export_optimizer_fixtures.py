"""Export optimizer test cases so the browser (TypeScript) implementation can be checked against
the Python reference implementation (app/src/lib/optimizer.test.ts)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.common.config import ROOT  # noqa: E402
from research.optimization.allocator import Market, optimize, optimize_fast, strategies, total_value  # noqa: E402

COVS = ["Limited", "Moderate", "Extensive"]
UNCS = ["Low", "Medium", "High"]


def case(ms, B, r, beta):
    st = strategies(ms, B, r, beta)
    return {
        "markets": [m.__dict__ for m in ms], "budget": B, "r": r, "beta": beta,
        "optimize": optimize(ms, B, r, beta).days,
        "optimize_fast": optimize_fast(ms, B, r, beta).days,
        "strategies": {k: v.days for k, v in st.items()},
        "values": {k: total_value(ms, v.days, r, beta) for k, v in st.items()},
    }


def main() -> None:
    rng = np.random.default_rng(2026)
    cases = []
    for _ in range(25):
        M = int(rng.integers(3, 8))
        ms = [Market(f"M{i}", round(float(rng.uniform(5, 400)), 1), COVS[rng.integers(0, 3)], UNCS[rng.integers(0, 3)],
                     float(rng.choice([1.0, 1.1, 1.25, 1.3, 1.5, 2.0]))) for i in range(M)]
        cases.append(case(ms, float(rng.integers(20, 400)), round(float(rng.uniform(1, 8)), 2), round(float(rng.uniform(0, 2)), 2)))
    planner = json.loads((ROOT / "app" / "public" / "data" / "planner.json").read_text())
    ms = [Market(m["name"], m["pool"], m["coverage"], m["uncertainty"], m["cost"], m["lo"], m["hi"]) for m in planner["markets"]]
    cases.append(case(ms, planner["budget"], planner["r"], planner["beta"]))
    out = ROOT / "app" / "src" / "lib" / "__fixtures__" / "optimizer_cases.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cases))
    print(f"wrote {len(cases)} cases -> {out}")


if __name__ == "__main__":
    main()
