"""Run the full research pipeline end to end.

    python scripts/run_pipeline.py               # acquisition (cached) + build + analysis + exports
    python scripts/run_pipeline.py --offline     # skip all network acquisition; use cached data

Stages
 1. Acquisition (cached, incremental): transactions, team directory, biographies, season rosters,
    Pipeline rankings, signing-tracker articles.
 2. Signing table (scope rules) -> outcome statistics (incremental fetch for new players).
 3. Ranked prospects, reported bonuses, outcomes, analytical dataset.
 4. Coverage audit, market, development, cost, modeling, optimization scenarios.
 5. Exports: processed tables, app JSON, report figures, numbers used in the written reports.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def stage(name: str):
    print(f"\n=== {name} ===", flush=True)
    return time.time()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="skip network acquisition")
    args = ap.parse_args()

    import pandas as pd

    from research.common.config import INTERIM

    if not args.offline:
        t = stage("1. acquisition (cached)")
        from research.acquisition import pipeline_rankings, rosters, signing_articles, teams, transactions
        from research.acquisition.people import fetch_bios, save

        transactions.fetch_transactions()
        teams.fetch_teams()
        tx = pd.read_parquet(INTERIM / "transactions_all.parquet")
        sfa_ids = tx.loc[tx.type_code == "SFA", "person_id"].dropna().astype(int).unique()
        save(fetch_bios(sfa_ids), "bios_sfa")
        rosters.fetch_rosters()
        pipeline_rankings.fetch_rankings()
        signing_articles.fetch_articles()
        signing_articles.fetch_threshold_lists()
        print(f"   done in {time.time() - t:.0f}s")

    t = stage("2. signing table")
    from research.cleaning.signings import build_signings

    signings, audit = build_signings()
    print(audit.to_string(index=False))
    if not args.offline:
        import importlib.util

        spec = importlib.util.spec_from_file_location("fetch_outcomes", Path(__file__).parent / "fetch_outcomes.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.main()

    t = stage("3. analytical dataset")
    from research.analysis.dataset import assemble
    from research.cleaning.outcomes import build_outcomes
    from research.cleaning.ranked import (attach_ranked_to_signings, attach_threshold_bonuses, build_ranked,
                                          link_threshold_reports)

    ranked, linked, bonus_audit = build_ranked(signings)
    s = attach_ranked_to_signings(signings, ranked)
    th = link_threshold_reports(signings)
    s = attach_threshold_bonuses(s, th)
    outcomes = build_outcomes(s)
    df = assemble(s, outcomes)
    print(f"   {len(df):,} signings; {int(df.analysis_eligible.sum()):,} in the analysis window")

    t = stage("4-5. analyses and exports")
    from research.export.build_outputs import build_all

    build_all(df, ranked, linked, th, signings, outcomes)
    print(f"   done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
