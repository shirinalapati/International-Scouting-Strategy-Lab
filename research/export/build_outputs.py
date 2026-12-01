"""Run every analysis and write processed tables, app data, figures and report numbers.

Single source of truth: every number quoted in the app, README and reports is read from the
files written here (reports/numbers.json and app/public/data/*.json).
"""

from __future__ import annotations

import json
import math
from datetime import date

import numpy as np
import pandas as pd

from research.analysis import cost as C
from research.analysis import development as D
from research.analysis import market as M
from research.analysis.coverage import coverage_by_period, debut_capture, selection_check_partial_years
from research.analysis.stats_utils import wilson
from research.common.config import APP_DATA, PROCESSED, REPORTS, ROOT, SAMPLE, load_config
from research.common.teams import ORGS, org_abbreviation
from research.export.examples import build_examples
from research.export.findings import build_findings
from research.modeling.validate import run_all as run_models
from research.optimization.allocator import monte_carlo, sensitivity, strategies, total_value
from research.optimization.scenarios import default_scenario

REPO_URL = "https://github.com/shirinalapati/International-Scouting-Strategy-Lab"


def _clean(o):
    """Make objects JSON-safe (NaN -> None, numpy -> python)."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if (o is None or math.isnan(o) or math.isinf(o)) else round(float(o), 6)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.DataFrame):
        return _clean(o.to_dict("records"))
    if o is pd.NA or o is pd.NaT:
        return None
    return o


def write_json(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as fh:
        json.dump(_clean(obj), fh, separators=(",", ":"), ensure_ascii=False)


def build_all(df, ranked, linked, threshold_linked, signings, outcomes) -> None:
    cfg = load_config()
    a = df[df.analysis_eligible].copy()
    out = {}

    # ---------------- coverage audit ----------------
    cap = debut_capture(signings)
    cov = coverage_by_period(df, ranked.assign(bonus_disclosed=ranked.bonus_disclosed), outcomes)
    sel = selection_check_partial_years(signings)
    cap.to_csv(PROCESSED / "coverage_debut_capture.csv", index=False)
    cov.to_csv(PROCESSED / "coverage_by_period.csv", index=False)
    sel.to_csv(PROCESSED / "coverage_selection_check.csv", index=False)
    disclosure = (df.groupby("period_label", sort=False)
                  .agg(period_open_year=("period_open_year", "first"), signings=("mlbam_id", "size"),
                       ranked=("ranked_at_signing", "sum"), bonus_reported=("reported_bonus_usd", "count"),
                       linked=("mlbam_id", "count"), appeared=("pathway_status", lambda s: int((s != "Never appeared").sum())))
                  .reset_index().sort_values("period_open_year"))
    disclosure["bonus_reported_share"] = disclosure.bonus_reported / disclosure.signings
    disclosure.to_csv(PROCESSED / "coverage_disclosure_by_period.csv", index=False)

    # Representativeness of the bonus-disclosed subset vs. all signings (same periods).
    thr = a[a.threshold_list_period]
    rep_rows = []
    for label, d in [("All recorded signings", thr), ("Bonus reported", thr[thr.reported_bonus_usd.notna()]),
                     ("Bonus not reported", thr[thr.reported_bonus_usd.isna()])]:
        rep_rows.append({"group": label, "n": len(d), "median_age": d.signing_age.median(),
                         "share_pitchers": (d.position_group == "Pitcher").mean(),
                         "share_dr": (d.market == "Dominican Republic").mean(),
                         "share_ven": (d.market == "Venezuela").mean(),
                         "share_cuba": (d.market == "Cuba").mean(),
                         "share_opening_day": d.opening_day.mean()})
    representativeness = pd.DataFrame(rep_rows)
    representativeness.to_csv(PROCESSED / "coverage_bonus_representativeness.csv", index=False)

    # ---------------- Module A: market ----------------
    cube = M.market_cube(a)
    conc = M.concentration_table(a)
    timing = M.timing_summary(a)
    bonus = M.bonus_distribution(a)
    conc.to_csv(PROCESSED / "market_concentration.csv", index=False)
    timing["by_group"].to_csv(PROCESSED / "timing_by_group.csv", index=False)
    timing["by_period"].to_csv(PROCESSED / "timing_by_period.csv", index=False)
    for k, v in bonus.items():
        v.to_csv(PROCESSED / f"bonus_{k}.csv", index=False)

    # ---------------- Module B: development ----------------
    windows = {"high_a_3": ("high_a", 3), "aa_5": ("aa", 5), "mlb_7": ("mlb", 7)}
    # Two conventions for the cancelled 2020 season (playable = skipped, calendar = counted).
    funnels_by_conv, cohort_by_conv, market_by_conv = {}, {}, {}
    for conv, cal in (("playable", False), ("calendar", True)):
        funnels_by_conv[conv] = {h: D.funnel(a, h, cal) for h in (3, 5, 7)}
        cohort_by_conv[conv] = {k: D.by_cohort(a, ms, h, cal) for k, (ms, h) in windows.items()}
        market_by_conv[conv] = {k: D.by_group(a, "market", ms, h, cal=cal) for k, (ms, h) in windows.items()}
    funnels, by_cohort, by_market = funnels_by_conv["playable"], cohort_by_conv["playable"], market_by_conv["playable"]
    pooled_market = {k: D.partial_pooling(a, "market", ms, h) for k, (ms, h) in windows.items()}
    by_age = D.by_group(a, "age_group", "aa", 5)
    by_pos = D.by_group(a, "position_group", "aa", 5)
    org_var = {"aa_5": D.org_variation(a, "aa", 5), "mlb_7": D.org_variation(a, "mlb", 7)}
    assoc = D.association_model(a, "aa", 5)
    cif_all = pd.concat([D.cumulative_incidence(a, "aa"), D.cumulative_incidence(a, "mlb")])
    a_cif = a.assign(acq=np.select([a.ranked_at_signing, a.reported_bonus_usd.notna()],
                                   ["Ranked Top 30/50", "Reported $300K+ (unranked)"], "Bonus not reported"))
    cif_groups = pd.concat([D.cumulative_incidence(a_cif, "aa", "acq"), D.cumulative_incidence(a_cif, "mlb", "acq")])
    for conv in funnels_by_conv:
        tag = "" if conv == "playable" else "_calendar"
        for h, f in funnels_by_conv[conv].items():
            f.to_csv(PROCESSED / f"funnel_{h}{tag}.csv", index=False)
        for k, v in cohort_by_conv[conv].items():
            v.to_csv(PROCESSED / f"by_cohort_{k}{tag}.csv", index=False)
        for k, v in market_by_conv[conv].items():
            v.to_csv(PROCESSED / f"by_market_{k}{tag}.csv", index=False)
    for k, v in org_var.items():
        v.to_csv(PROCESSED / f"org_variation_{k}.csv", index=False)
    assoc.to_csv(PROCESSED / "association_model_aa5.csv", index=False)
    cif_all.to_csv(PROCESSED / "cumulative_incidence_all.csv", index=False)
    cif_groups.to_csv(PROCESSED / "cumulative_incidence_groups.csv", index=False)

    # Sensitivity: excluding players who never appeared in an affiliated game.
    sens_never = {}
    for key, (ms, h) in {"aa_5": ("aa", 5), "mlb_7": ("mlb", 7)}.items():
        e = D.eligible(a, h)
        col = f"reached_{ms}_by_{h}"
        appeared = e[e.pathway_status != "Never appeared"]
        sens_never[key] = {"all_rate": float(e[col].mean()), "all_n": int(e[col].notna().sum()),
                           "appeared_rate": float(appeared[col].mean()), "appeared_n": int(appeared[col].notna().sum())}

    # ---------------- Module C: cost ----------------
    tiers_by_conv = {"playable": C.tier_outcomes(a, False), "calendar": C.tier_outcomes(a, True)}
    tiers = tiers_by_conv["playable"]
    eff = C.bonus_efficiency(a, reps=cfg["analysis"]["bootstrap_reps"], seed=cfg["project"]["random_seed"])
    pt_sources = C.playing_time_sources(a, reps=cfg["analysis"]["bootstrap_reps"], seed=cfg["project"]["random_seed"])
    pool_adj = C.nominal_vs_real(a)
    tiers.to_csv(PROCESSED / "bonus_tier_outcomes.csv", index=False)
    tiers_by_conv["calendar"].to_csv(PROCESSED / "bonus_tier_outcomes_calendar.csv", index=False)
    eff.to_csv(PROCESSED / "bonus_efficiency.csv", index=False)
    pool_adj.to_csv(PROCESSED / "bonus_tier_pool_adjusted_crosstab.csv")
    pd.DataFrame(pt_sources).T.to_csv(PROCESSED / "mlb_playing_time_sources.csv")

    # Pool-adjusted tier sensitivity for AA within 5 seasons.
    pools = pd.read_csv(ROOT / "config" / "bonus_pools.csv").groupby("period_open_year").initial_pool_usd.mean()
    w = C.OUTCOME_WINDOWS["aa_5"]
    e5 = a[a.period_open_year.isin(w["periods"]) & (a.eligible_5 == True)].copy()  # noqa: E712
    e5["adj"] = e5.reported_bonus_usd * pools.loc[2018] / e5.period_open_year.map(pools)
    e5["tier_adj"] = e5.adj.map(C.tier_of)
    from research.analysis.stats_utils import proportion_table

    tier_adj = proportion_table(e5, "tier_adj", "reached_aa_by_5")
    tier_adj.to_csv(PROCESSED / "bonus_tier_outcomes_pool_adjusted.csv", index=False)

    # ---------------- Module D: modeling ----------------
    models = run_models(a)
    model_rows = []
    for key, res in models.items():
        p = res["pooled"].copy()
        p["validation"] = key
        model_rows.append(p)
        res["folds"].assign(validation=key).to_csv(PROCESSED / f"model_folds_{key}.csv", index=False)
        res["calibration"].to_csv(PROCESSED / f"model_calibration_{key}.csv", index=False)
        res["subgroups"].to_csv(PROCESSED / f"model_subgroups_{key}.csv", index=False)
    model_summary = pd.concat(model_rows, ignore_index=True)
    model_summary.to_csv(PROCESSED / "model_validation_summary.csv", index=False)

    # ---------------- Module E: optimization ----------------
    sc = default_scenario(a)
    ms, B, r, beta = sc["markets"], sc["budget"], sc["r"], sc["beta"]
    strat = strategies(ms, B, r, beta)
    opt_val = total_value(ms, strat["Optimized Scenario"].days, r, beta)
    strat_rows = [{"strategy": k, "days": v.days, "spent": v.spent, "unallocated": v.unallocated,
                   "value": total_value(ms, v.days, r, beta),
                   "relative_value": total_value(ms, v.days, r, beta) / opt_val} for k, v in strat.items()]
    mc = monte_carlo(ms, B, r, beta, draws=2000, seed=cfg["project"]["random_seed"])
    sens = sensitivity(ms, B, r, beta)
    pd.DataFrame(strat_rows).to_csv(PROCESSED / "planner_default_strategies.csv", index=False)
    pd.DataFrame(sens).to_csv(PROCESSED / "planner_default_sensitivity.csv", index=False)
    # How the optimized plan changes with the overall pool size (the most influential assumption).
    from dataclasses import replace as _replace

    scale_rows = []
    for factor in (0.5, 1.0, 2.0, 4.0):
        scaled = [_replace(m, pool=m.pool * factor) for m in ms]
        st_s = strategies(scaled, B, r, beta)
        ov = total_value(scaled, st_s["Optimized Scenario"].days, r, beta)
        scale_rows.append({"pool_scale": factor, "pool_total": sum(m.pool for m in scaled),
                           "optimized_days": st_s["Optimized Scenario"].days,
                           "equal_relative_value": total_value(scaled, st_s["Equal Allocation"].days, r, beta) / ov,
                           "balanced_relative_value": total_value(scaled, st_s["Balanced Strategy"].days, r, beta) / ov})
    pd.DataFrame(scale_rows).to_csv(PROCESSED / "planner_pool_scale.csv", index=False)

    # Historical context per planner market (displayed next to assumptions; never used automatically).
    ctx = []
    bm_aa = by_market["aa_5"].set_index("market")
    bm_mlb = by_market["mlb_7"].set_index("market")
    for c in sc["context"]:
        mkt = c["market"]
        row = dict(c)
        for key, t in (("aa_5", bm_aa), ("mlb_7", bm_mlb)):
            if mkt in t.index:
                rr = t.loc[mkt]
                row[key] = {"rate": rr.rate, "low": rr.ci_low, "high": rr.ci_high, "n": int(rr.n),
                            "suppressed": bool(rr.suppressed)}
        conc_row = conc.set_index("market").loc[mkt] if mkt in set(conc.market) else None
        if conc_row is not None:
            row["organizations"] = int(conc_row.organizations)
            row["top3_org_share"] = float(conc_row.top3_org_share)
        ctx.append(row)

    # Summary ranges quoted in text (computed, never typed by hand).
    sel_ratios = []
    for s in range(2011, 2016):
        rec = sel[(sel.debut_season == s) & sel.recorded]
        unrec = sel[(sel.debut_season == s) & ~sel.recorded]
        if len(rec) and len(unrec) and float(unrec.reached_mlb.iloc[0]) > 0:
            sel_ratios.append(float(rec.reached_mlb.iloc[0]) / float(unrec.reached_mlb.iloc[0]))
    late_cap = cap[cap.debut_season >= 2016].capture_rate

    # ---------------- examples & findings ----------------
    examples = build_examples(df)
    numbers = {
        "selection_mlb_ratio_range": [min(sel_ratios), max(sel_ratios)],
        "capture_range_2016_on": [float(late_cap.min()), float(late_cap.max())],
        "generated": date.today().isoformat(),
        "outcome_cutoff": cfg["scope"]["outcome_cutoff_date"],
        "transactions_through": cfg["acquisition"]["transactions_end"],
        "scope_audit": pd.read_csv(PROCESSED / "scope_filter_audit.csv").to_dict("records"),
        "all_signings": int(len(df)),
        "analysis_signings": int(len(a)),
        "analysis_periods": [int(y) for y in sorted(a.period_open_year.unique())],
        "unique_players": int(a.mlbam_id.nunique()),
        "markets": int(a.market.nunique()),
        "birth_countries": int(a.birth_country.nunique()),
        "organizations": int(a.signing_org_id.nunique()),
        "disclosed_bonuses": int(a.reported_bonus_usd.notna().sum()),
        "ranked_signings": int(a.ranked_at_signing.sum()),
        "linked_professional": int(a.mlbam_id.notna().sum()),
        "appeared_affiliated": int((a.pathway_status != "Never appeared").sum()),
        "eligible": {str(h): int((a[f"eligible_{h}"] == True).sum()) for h in (3, 5, 7)},  # noqa: E712
        "debut_capture": cap.to_dict("records"),
        "coverage_by_period": cov.to_dict("records"),
        "selection_check": sel.to_dict("records"),
        "representativeness": representativeness.to_dict("records"),
        "disclosure_by_period": disclosure.to_dict("records"),
        "ranked_lists": ranked.groupby("list_year").agg(n=("mlbam_id", "size"), on_list=("on_archived_list", "sum"),
                                                         disclosed=("bonus_disclosed", "sum"),
                                                         in_scope=("in_transaction_scope", "sum")).reset_index().to_dict("records"),
        "tracker_matching": linked.match_confidence.value_counts().to_dict(),
        "threshold_matching": threshold_linked.match_confidence.value_counts().to_dict(),
        "bio_validation": _bio_validation(ranked),
        "market_concentration": conc.to_dict("records"),
        "timing_by_group": timing["by_group"].to_dict("records"),
        "timing_by_period": timing["by_period"].to_dict("records"),
        "bonus_by_period_all": bonus["by_period_all"].to_dict("records"),
        "bonus_by_market": bonus["by_market"].to_dict("records"),
        "pool_share": bonus["pool_share"].to_dict("records"),
        "funnels": {str(h): f.to_dict("records") for h, f in funnels.items()},
        "funnels_calendar": {str(h): f.to_dict("records") for h, f in funnels_by_conv["calendar"].items()},
        "by_cohort": {k: v.to_dict("records") for k, v in by_cohort.items()},
        "by_cohort_calendar": {k: v.to_dict("records") for k, v in cohort_by_conv["calendar"].items()},
        "by_market": {k: v.to_dict("records") for k, v in by_market.items()},
        "pooled_market": {k: v.to_dict("records") for k, v in pooled_market.items()},
        "by_age_aa5": by_age.to_dict("records"),
        "by_position_aa5": by_pos.to_dict("records"),
        "org_variation": {k: v.to_dict("records") for k, v in org_var.items()},
        "association_aa5": assoc.to_dict("records"),
        "sensitivity_never_appeared": sens_never,
        "tiers": tiers.to_dict("records"),
        "tiers_calendar": tiers_by_conv["calendar"].to_dict("records"),
        "tiers_pool_adjusted_aa5": tier_adj.to_dict("records"),
        "efficiency": eff.to_dict("records"),
        "playing_time": pt_sources,
        "models": model_summary.to_dict("records"),
        "model_folds": {k: v["folds"].to_dict("records") for k, v in models.items()},
        "model_market_delta": {k: v["market_brier_delta"] for k, v in models.items()},
        "model_calibration": {k: v["calibration"].to_dict("records") for k, v in models.items()},
        "planner_default": {"markets": [m.__dict__ for m in ms], "budget": B, "r": r, "beta": beta,
                            "strategies": strat_rows, "monte_carlo": mc, "sensitivity": sens[:10], "context": ctx,
                            "pool_scale": scale_rows},
        "examples": examples,
    }
    findings = build_findings(numbers)
    numbers["findings"] = findings
    write_json(REPORTS / "numbers.json", numbers)

    # ---------------- app data ----------------
    markets_order = list(conc.market)
    orgs_order = sorted(ORGS, key=lambda o: ORGS[o][1])
    org_abbr = [ORGS[o][1] for o in orgs_order]
    pos_order = ["Pitcher", "Position player", "Two-way", "Unknown"]
    cube_rows = [[int(r.period_open_year), markets_order.index(r.market), org_abbr.index(r.org) if r.org in org_abbr else -1,
                  pos_order.index(r.position_group) if r.position_group in pos_order else 3, int(r.signings), int(r.disclosed)]
                 for r in cube.itertuples()]
    periods = (a.groupby(["period_open_year", "period_label", "period_era"]).size().reset_index(name="signings"))
    meta = {
        "generated": numbers["generated"], "outcome_cutoff": numbers["outcome_cutoff"],
        "transactions_through": numbers["transactions_through"],
        "signings": numbers["analysis_signings"], "players": numbers["unique_players"],
        "markets": numbers["markets"], "birth_countries": numbers["birth_countries"],
        "organizations": numbers["organizations"], "disclosed_bonuses": numbers["disclosed_bonuses"],
        "periods": periods.to_dict("records"), "repo_url": REPO_URL,
        "report_url": f"{REPO_URL}/blob/main/reports/research_report.md",
        "report_pdf_url": f"{REPO_URL}/blob/main/reports/research_report.pdf",
        "coverage": cov[["period_label", "recorded_signings", "debut_capture_rate", "coverage_class",
                         "disclosed_bonuses", "ranked_prospects_listed"]].to_dict("records"),
        "early_coverage": cap[cap.debut_season <= 2015].to_dict("records"),
        "selection_mlb_ratio_range": numbers["selection_mlb_ratio_range"],
        "capture_range_2016_on": numbers["capture_range_2016_on"],
        "scope_audit": numbers["scope_audit"],
        "tracker_matching": numbers["tracker_matching"],
        "threshold_matching": numbers["threshold_matching"],
        "bio_validation": numbers["bio_validation"],
        "eligible": numbers["eligible"],
        "all_signings": numbers["all_signings"],
        "models": [r for r in numbers["models"] if r["model"] in ("base", "prominence", "signing_time", "signing_time_plus_market")],
        "model_market_delta": numbers["model_market_delta"],
        "pool_periods": [int(y) for y in sorted(pd.read_csv(ROOT / "config" / "bonus_pools.csv").period_open_year.unique())],
    }
    # Compact per-signing rows so every Market Overview view applies the same filters:
    # [period_open_year, market, org, position group, days from period open, reported bonus|null,
    #  ranked (0/1), threshold-list period (0/1)]
    countries = sorted(a.birth_country.dropna().unique())
    rows = [[int(r.period_open_year), markets_order.index(r.market),
             org_abbr.index(org_abbreviation(r.signing_org_id)) if org_abbreviation(r.signing_org_id) in org_abbr else -1,
             pos_order.index(r.position_group) if r.position_group in pos_order else 3, int(r.days_from_period_open),
             (float(r.reported_bonus_usd) if pd.notna(r.reported_bonus_usd) else None), int(bool(r.ranked_at_signing)),
             int(bool(r.threshold_list_period)), countries.index(r.birth_country)]
            for r in a.itertuples()]
    pools_df = pd.read_csv(ROOT / "config" / "bonus_pools.csv")
    pools_by_year = {int(y): {row.org_abbreviation: int(row.initial_pool_usd) for row in g.itertuples()}
                     for y, g in pools_df.groupby("period_open_year")}
    market_json = {
        "markets": markets_order, "orgs": org_abbr, "orgNames": {ORGS[o][1]: ORGS[o][0] for o in orgs_order},
        "positions": pos_order, "rows": rows, "countries": countries, "pools": pools_by_year,
        "rowColumns": ["year", "market", "org", "position", "days", "bonus", "ranked", "thresholdPeriod", "country"],
        "concentration": conc[["market", "signings", "organizations", "top3_org_share", "top3_random_benchmark",
                               "org_hhi", "hhi_random_benchmark", "share_2015_17", "share_2024_26",
                               "median_signing_age", "pitcher_share"]].to_dict("records"),
        "timing": {"by_group": timing["by_group"].to_dict("records"), "curve": timing["curve"].to_dict("records"),
                   "by_period": timing["by_period"].to_dict("records")},
        "bonus": {"by_period_all": bonus["by_period_all"].to_dict("records"),
                  "by_market": bonus["by_market"].to_dict("records"),
                  "pool_share": bonus["pool_share"].to_dict("records")},
        "findings": [f for f in findings if f["page"] == "market"],
    }
    outcomes_json = {
        "funnel": {conv: {str(h): f.to_dict("records") for h, f in fs.items()} for conv, fs in funnels_by_conv.items()},
        "by_cohort": {conv: {k: v.to_dict("records") for k, v in cs.items()} for conv, cs in cohort_by_conv.items()},
        "by_market": {conv: {k: v.to_dict("records") for k, v in mk.items()} for conv, mk in market_by_conv.items()},
        "tiers": {conv: t.to_dict("records") for conv, t in tiers_by_conv.items()},
        "playing_time": pt_sources,
        "cif": cif_groups.to_dict("records"),
        "examples": examples,
        "findings": [f for f in findings if f["page"] == "outcomes"],
    }
    planner_json = {
        "markets": [{"name": m.name, "pool": m.pool, "coverage": m.coverage, "uncertainty": m.uncertainty,
                     "cost": m.cost, "lo": m.lo, "hi": m.hi} for m in ms],
        "budget": B, "r": r, "beta": beta, "context": ctx, "n_periods": sc["n_periods"],
        "python_reference": {"strategies": strat_rows, "robustness_label": mc["robustness_label"]},
        "findings": [f for f in findings if f["page"] == "planner"],
    }
    write_json(APP_DATA / "meta.json", meta)
    write_json(APP_DATA / "market.json", market_json)
    write_json(APP_DATA / "outcomes.json", outcomes_json)
    write_json(APP_DATA / "planner.json", planner_json)
    write_json(APP_DATA / "players.json", players_table(a))

    # ---------------- sample data (committed) ----------------
    sample_cols = ["mlbam_id", "player_name", "birth_country", "market", "position_group", "signing_date", "period_label",
                   "signing_org", "ranked_at_signing", "reported_bonus_usd", "bonus_disclosure_status", "highest_level_name",
                   "mlb_debut_date", "pathway_status", "eligible_5", "reached_aa_by_5", "eligible_7", "reached_mlb_by_7"]
    a[a.period_open_year <= 2018].sample(40, random_state=cfg["project"]["random_seed"])[sample_cols].to_csv(
        SAMPLE / "signings_sample.csv", index=False)

    # ---------------- figures ----------------
    from research.export.figures import make_figures
    make_figures(numbers, a)
    print(f"   wrote reports/numbers.json, {len(findings)} findings, app data in {APP_DATA}")


def _bio_validation(ranked: pd.DataFrame) -> dict:
    both = ranked[(ranked.n_tracker_amounts > 0) & ranked.bio_bonus_usd.notna()]
    agree = (abs(both.bio_bonus_usd - both.reported_bonus_usd) / both.reported_bonus_usd <= 0.02)
    return {"overlap": int(len(both)), "agree": int(agree.sum()), "agreement_rate": float(agree.mean()) if len(both) else None}


STATUS_CODES = {"Reached MLB": 0, "Active": 1, "Left affiliated ball": 2, "Never appeared": 3}


def players_table(a: pd.DataFrame) -> dict:
    cols = ["id", "name", "country", "org", "period", "year", "bonus", "bonusStatus", "level", "mlbDebut", "status",
            "followup"]
    rows = []
    for r in a.sort_values(["period_open_year", "player_name"]).itertuples():
        bonus_status = (0 if pd.notna(r.reported_bonus_usd) else (1 if r.ranked_at_signing else 2))
        rows.append([
            int(r.mlbam_id), r.player_name, r.birth_country, org_abbreviation(r.signing_org_id) or "",
            r.period_label, int(r.period_open_year),
            float(r.reported_bonus_usd) if pd.notna(r.reported_bonus_usd) else None, bonus_status,
            int(r.highest_level), (int(str(r.mlb_debut_date)[:4]) if isinstance(r.mlb_debut_date, str) else None),
            STATUS_CODES.get(r.pathway_status, 3), int(r.followup_seasons),
        ])
    return {"columns": cols, "rows": rows,
            "levels": {0: "No affiliated games", 1: "Rookie / DSL", 2: "Rookie Adv. / Short-season A", 3: "Single-A",
                       4: "High-A", 5: "Double-A", 6: "Triple-A", 7: "MLB"},
            "statuses": {v: k for k, v in STATUS_CODES.items()},
            "bonusStatuses": {0: "Reported", 1: "Ranked; not reported", 2: "Not reported"}}
