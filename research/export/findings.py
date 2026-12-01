"""Evidence-backed findings, generated from computed results (reports/numbers.json).

Confidence labels have defined meanings (no arbitrary scores):
* Strongly supported: comprehensive-coverage data, 95% intervals clearly separate the compared
  groups, and the result holds in the sensitivity checks reported alongside it.
* Suggestive: direction is consistent, but the sample is small, coverage is partial, or plausible
  confounders (age, selection, reporting) cannot be separated.
* Inconclusive: intervals overlap or data are insufficient to say.
* Hypothetical scenario result: an output of the planner under stated assumptions; not evidence.
"""

from __future__ import annotations


def pct(x, d=0):
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def money(x):
    if x is None:
        return "n/a"
    return f"${x / 1e6:.1f}M" if x >= 1e6 else f"${x / 1e3:.0f}K"


def _get(rows, **kw):
    for r in rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    return None


def build_findings(n: dict) -> list[dict]:
    f = []
    conc = {r["market"]: r for r in n["market_concentration"]}
    dr, ven, mex = conc.get("Dominican Republic", {}), conc.get("Venezuela", {}), conc.get("Mexico", {})
    f.append({
        "id": "market-composition", "page": "market", "confidence": "Strongly supported",
        "title": "Two countries supply most recorded signings",
        "observed": (f"The Dominican Republic ({pct(dr.get('share'))}) and Venezuela ({pct(ven.get('share'))}) account for "
                     f"{pct((dr.get('share') or 0) + (ven.get('share') or 0))} of {n['analysis_signings']:,} recorded signings "
                     f"(2015-16 to 2026). Venezuela's share rose from {pct(ven.get('share_2015_17'))} (2015-17) to "
                     f"{pct(ven.get('share_2024_26'))} (2024-26)."),
        "why": "Where clubs sign players is where scouting coverage is concentrated today; it is not a measure of where talent exists.",
        "next": "Compare these shares with the organization's own evaluation counts by market.",
        "denominator": f"{n['analysis_signings']:,} recorded signings",
    })
    ps = n["pool_share"]
    lo = min(r["documented_share_of_pools"] for r in ps)
    hi = max(r["documented_share_of_pools"] for r in ps)
    tg = {r["group"]: r for r in n["timing_by_group"]}
    rep = tg.get("Reported $300K+ (unranked)", {})
    rk = tg.get("Ranked Top 30/50", {})
    nr = tg.get("Bonus not reported", {})
    disclosed_share_lo = min(r["bonus_reported_share"] for r in n["disclosure_by_period"] if r["period_open_year"] >= 2018)
    disclosed_share_hi = max(r["bonus_reported_share"] for r in n["disclosure_by_period"] if r["period_open_year"] >= 2018)
    f.append({
        "id": "pool-concentration", "page": "market", "confidence": "Strongly supported",
        "title": "Most bonus-pool money goes to a small group of opening-day deals",
        "observed": (f"Publicly reported signings of $300K or more ({pct(disclosed_share_lo)}-{pct(disclosed_share_hi)} of each period's signings) "
                     f"account for at least {pct(lo)}-{pct(hi)} of league-wide initial bonus pools in every period from 2018-19 to 2026. "
                     f"{pct(rk.get('opening_day_share'))} of ranked prospects and {pct(rep.get('opening_day_share'))} of other $300K+ signings "
                     f"were completed on the period's opening day, versus {pct(nr.get('opening_day_share'))} of signings without a reported bonus."),
        "why": "The scarce, contested part of the market is decided before or at the opening of the period; most other signings happen afterwards with little public price information.",
        "next": "Internal records of when players were first evaluated would show how early these decisions are effectively made.",
        "denominator": "Reported bonuses vs. initial pools (8 periods); signing dates for all recorded signings",
    })
    f.append({
        "id": "mexico-concentration", "page": "market", "confidence": "Suggestive",
        "title": "Acquisition activity is most concentrated in Mexico",
        "observed": (f"The three most active organizations account for {pct(mex.get('top3_org_share'))} of recorded Mexican signings, "
                     f"versus {pct(dr.get('top3_org_share'))} in the Dominican Republic and {pct(ven.get('top3_org_share'))} in Venezuela "
                     f"(concentration index {mex.get('org_hhi', 0):.0f} vs. {mex.get('hhi_random_benchmark', 0):.0f} expected if signings were spread at random)."),
        "why": "Uneven participation can signal markets where relationships or access matter; it does not measure scouting competition.",
        "next": "Players acquired from Mexican League clubs by purchase are not in the signing log; internal acquisition records would complete the picture.",
        "denominator": f"{mex.get('signings', 0):,} recorded Mexican signings",
    })
    f7 = {r["milestone"]: r for r in n["funnels"]["7"]}
    f.append({
        "id": "funnel", "page": "outcomes", "confidence": "Strongly supported",
        "title": "Most signees never reach the upper minors",
        "observed": (f"Of {f7['aa']['n']:,} players signed from 2015-16 to 2018-19, {pct(f7['aa']['rate'], 1)} reached Double-A and "
                     f"{pct(f7['mlb']['rate'], 1)} reached MLB within seven playable seasons."),
        "why": "Base rates are the starting point for any expectation about a signing class.",
        "next": "Internal grades at signing would show how much better than these base rates the organization's evaluations were.",
        "denominator": f"{f7['aa']['n']:,} players with seven completed seasons",
    })
    t = {r["bonus_group"]: r for r in n["tiers"] if r["outcome"] == "aa_5"}
    low, top, nrep = t.get("$300K-$499K", {}), t.get("$2M+", {}), t.get("Not reported", {})
    f.append({
        "id": "bonus-gradient", "page": "outcomes", "confidence": "Strongly supported",
        "title": "Higher reported bonuses go with much higher development rates",
        "observed": (f"Double-A within five seasons rises from {pct(low.get('rate'))} for $300K-$499K bonuses (n={low.get('n')}) to "
                     f"{pct(top.get('rate'))} for $2M+ (n={top.get('n')}), versus {pct(nrep.get('rate'), 1)} for signings without a reported bonus "
                     f"(n={nrep.get('n'):,}; 2018-19 to 2021-22 periods)."),
        "why": "Price reflects consensus evaluation and also buys opportunity (higher-bonus players may get more chances); the gradient is an association, not proof that money causes development.",
        "next": "Separating evaluation quality from opportunity needs internal grades and playing-time decisions.",
        "denominator": f"{sum((r.get('n') or 0) for r in t.values()):,} players with five completed seasons",
    })
    split = {r["pt_group"]: r for r in n["playing_time_split"]}
    rep_pt = split.get("Bonus reported", {})
    early = split.get("No reported bonus: signed in first 30 days, not Cuban-born", {})
    later = split.get("No reported bonus: signed later or Cuban-born", {})
    no_rep_share = (early.get("share_playing_time") or 0) + (later.get("share_playing_time") or 0)
    no_rep_signings = (early.get("share_signings") or 0) + (later.get("share_signings") or 0)
    f.append({
        "id": "playing-time-source", "page": "outcomes", "confidence": "Strongly supported",
        "title": "Most MLB playing time came from players without a reported bonus",
        "observed": (f"For players signed 2015-16 to 2018-19, signings with a reported bonus were {pct(rep_pt.get('share_signings'))} of signings and produced "
                     f"{pct(rep_pt.get('share_playing_time'))} of the group's MLB playing time. Players without a reported bonus ({pct(no_rep_signings)} of signings) "
                     f"produced {pct(no_rep_share)}, including {pct(early.get('share_playing_time'))} from non-Cuban players signed in the first 30 days of a period."),
        "why": "Per player, high bonuses hit far more often, but most eventual big leaguers come from the large pool of lower-profile signings, which is where private scouting information has the most room to add value.",
        "next": "'No reported bonus' is not the same as a low bonus (some later or Cuban signings received large unreported bonuses); internal bonus records would remove this ambiguity.",
        "denominator": f"{n['mlb_concentration']['signings']:,} signings; {n['mlb_concentration']['mlb_players']} reached MLB",
    })
    coh = {r["period_label"]: r for r in n["by_cohort"]["aa_5"]}
    first2 = [coh.get("2015-16", {}).get("rate"), coh.get("2016-17", {}).get("rate")]
    last2 = [coh.get("2020-21", {}).get("rate"), coh.get("2021-22", {}).get("rate")]
    f.append({
        "id": "cohort-decline", "page": "outcomes", "confidence": "Suggestive",
        "title": "Recent signing classes reached Double-A less often",
        "observed": (f"Double-A within five seasons fell from {pct(min(first2))}-{pct(max(first2))} for the 2015-16 and 2016-17 classes to "
                     f"{pct(min(last2), 1)}-{pct(max(last2), 1)} for the 2020-21 and 2021-22 classes, using the same five-season window."),
        "why": "Historical base rates may overstate what recent classes will achieve.",
        "next": "Likely contributors (the cancelled 2020 season, the 2021 reduction in affiliated teams, larger classes) cannot be separated with public data.",
        "denominator": "7 signing classes with five completed seasons",
    })
    bm = {r["market"]: r for r in n["by_market"]["aa_5"]}
    cuba, dom = bm.get("Cuba", {}), bm.get("Dominican Republic", {})
    f.append({
        "id": "market-outcomes", "page": "outcomes", "confidence": "Suggestive",
        "title": "Market differences in outcomes mostly reflect who gets signed",
        "observed": (f"Cuban-born signees reached Double-A within five seasons at {pct(cuba.get('rate'))} (n={cuba.get('n')}) versus "
                     f"{pct(dom.get('rate'), 1)} for Dominican-born signees (n={dom.get('n'):,}). Cuban signees are older at signing "
                     f"and more often ranked; many had professional experience in Cuba."),
        "why": "Market-level rates describe the players clubs chose to sign, not inherent talent in a country, and must not be applied to individual players.",
        "next": "Internal data on evaluated-but-unsigned players is needed to compare markets on a like-for-like basis.",
        "denominator": "Players with five completed seasons, by birth country",
    })
    models = {(r["validation"], r["model"]): r for r in n["models"]}
    rt = models.get(("high_a_3_realtime", "signing_time"), {})
    aa = models.get(("aa_5_out_of_time", "signing_time"), {})
    aam = models.get(("aa_5_out_of_time", "signing_time_plus_market"), {})
    f.append({
        "id": "modeling", "page": "report", "confidence": "Strongly supported",
        "title": "Public signing information separates groups but cannot forecast individuals",
        "observed": (f"Signing-time models ranked players better than chance (AUC {aa.get('auc', 0):.2f} for Double-A within five seasons) but "
                     f"improved accuracy over a simple base rate by only {pct(aa.get('brier_skill'), 1)} (Brier skill). In a strict real-time test, "
                     f"a model fit on earlier classes predicted {pct(rt.get('mean_pred'), 1)} of recent signees would reach High-A within three seasons; "
                     f"{pct(rt.get('observed_rate'), 1)} did. Adding market changed the Brier score by "
                     f"{(aam.get('brier', 0) - aa.get('brier', 0)):+.4f}, which is within noise."),
        "why": "A public-data prospect model would add little; the predictive value lies in information clubs hold privately.",
        "next": "Re-run the same validation with internal grades at signing as inputs.",
        "denominator": "Chronological validation on later signing classes",
    })
    pdf = n["planner_default"]
    strat = {r["strategy"]: r for r in pdf["strategies"]}
    names = [m["name"] for m in pdf["markets"]]
    opt_days = strat["Optimized Scenario"]["days"]
    top_i = max(range(len(opt_days)), key=lambda i: opt_days[i])
    sens = pdf["sensitivity"][0] if pdf["sensitivity"] else {}
    f.append({
        "id": "planner-default", "page": "planner", "confidence": "Hypothetical scenario result",
        "title": "Under the default assumptions, extra effort goes where coverage is thinnest relative to pool size",
        "observed": (f"With {pdf['budget']} discretionary scout-days, the optimized scenario assigns {opt_days[top_i]} to {names[top_i]}. "
                     f"An equal split reaches {pct(strat['Equal Allocation']['relative_value'])} of the optimized modeled value and the balanced rule "
                     f"{pct(strat['Balanced Strategy']['relative_value'])}. Across {pdf['monte_carlo']['draws']:,} perturbed scenarios the allocation is "
                     f"{pdf['monte_carlo']['robustness_label'].lower()} (median reallocation {pct(pdf['monte_carlo']['median_reallocation_share'])} of the budget). "
                     f"The most influential single assumption is {sens.get('market', '')}'s {sens.get('change', '').replace('coverage ', 'coverage level (set to ').replace('uncertainty ', 'uncertainty (set to ')}"
                     f"{')' if ('coverage' in sens.get('change', '') or 'uncertainty' in sens.get('change', '')) else ''}, which moves {sens.get('days_moved', 0)} scout-days."),
        "why": "The planner makes assumptions explicit and shows which ones drive the decision.",
        "next": "Replace assumed pool sizes and coverage with internal evaluation and scout-day records.",
        "denominator": "Hypothetical scenario (no historical denominator)",
    })
    ov = n["org_variation"]["aa_5"]
    distinct = sum(1 for r in ov if r.get("interval_excludes_overall"))
    f.append({
        "id": "org-variation", "page": "report", "confidence": "Suggestive",
        "title": "A minority of organizations differ from the league after partial pooling",
        "observed": (f"After shrinking each organization's Double-A-within-five-seasons rate toward the league rate, {distinct} of {len(ov)} "
                     f"organizations have 95% intervals that exclude the league rate."),
        "why": "Organization differences combine signing strategy, development and promotion policy; public data cannot separate them.",
        "next": "Internal development data would show whether differences come from selection or development.",
        "denominator": "30 organizations, players with five completed seasons",
    })
    return f
