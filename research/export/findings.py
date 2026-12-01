"""Evidence-backed findings, generated from computed results (reports/numbers.json).

Confidence labels have defined meanings (no arbitrary scores):
* Strongly supported: comprehensive-coverage data, 95% intervals clearly separate the compared
  groups, and the result holds in the sensitivity checks reported alongside it (including both
  conventions for the cancelled 2020 season where it matters).
* Suggestive: direction is consistent, but the sample is small, coverage or definitions are
  partial, or plausible confounders (age, selection, reporting) cannot be separated.
* Inconclusive: the result changes with reasonable analytical choices or intervals overlap.
* Hypothetical scenario result: an output of the planner under stated assumptions; not evidence.
"""

from __future__ import annotations


def pct(x, d=0):
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def build_findings(n: dict) -> list[dict]:
    f = []
    conc = {r["market"]: r for r in n["market_concentration"]}
    dr, ven = conc.get("Dominican Republic", {}), conc.get("Venezuela", {})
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
    rep, rk, nr = tg.get("Reported $300K+ (unranked)", {}), tg.get("Ranked Top 30/50", {}), tg.get("Bonus not reported", {})
    recent = [r for r in n["disclosure_by_period"] if r["period_open_year"] >= 2018]
    f.append({
        "id": "pool-concentration", "page": "market", "confidence": "Strongly supported",
        "title": "Most bonus-pool money goes to a small group of opening-day deals",
        "observed": (f"From 2018-19 to 2026, publicly reported signings of $300K or more ({pct(min(r['bonus_reported_share'] for r in recent))}-"
                     f"{pct(max(r['bonus_reported_share'] for r in recent))} of each period's signings) account for at least {pct(lo)}-{pct(hi)} "
                     f"of league-wide initial bonus pools in every period. Over the same periods, {pct(rk.get('opening_day_share'))} of ranked "
                     f"prospects and {pct(rep.get('opening_day_share'))} of other $300K+ signings were completed on opening day, versus "
                     f"{pct(nr.get('opening_day_share'))} of signings without a reported bonus."),
        "why": "The scarce, contested part of the market is completed at the opening of the period; most other signings happen afterwards with little public price information.",
        "next": "Internal records of when players were first evaluated would show how early these decisions are effectively made.",
        "denominator": "Reported bonuses vs. initial pools (8 periods); signing dates, 2018-19 to 2026",
    })

    large = [r for r in n["market_concentration"] if r["signings"] >= 200]
    top = max(large, key=lambda r: r["top3_org_share"] - r["top3_random_benchmark"])
    others = ", ".join(f"{r['market']} {pct(r['top3_org_share'])} vs. {pct(r['top3_random_benchmark'])}"
                       for r in large if r["market"] in ("Dominican Republic", "Venezuela"))
    f.append({
        "id": "market-concentration", "page": "market", "confidence": "Suggestive",
        "title": f"Among large markets, acquisition activity is most concentrated in {top['market']}",
        "observed": (f"Among markets with at least 200 recorded signings, the three most active organizations account for "
                     f"{pct(top['top3_org_share'])} of {top['market']}'s {top['signings']:,} signings, versus {pct(top['top3_random_benchmark'])} "
                     f"expected if those signings were spread at random across 30 clubs ({others}). Smaller markets also look concentrated, "
                     f"but with too few signings to distinguish that from chance."),
        "why": "Uneven participation can signal markets where relationships or access matter; it does not measure scouting competition.",
        "next": "Players acquired from Mexican League clubs by purchase are not in the signing log; internal acquisition records would complete the picture.",
        "denominator": f"{top['signings']:,} recorded signings in {top['market']}",
    })

    f7, f7c = ({r["milestone"]: r for r in n[k]["7"]} for k in ("funnels", "funnels_calendar"))
    f.append({
        "id": "funnel", "page": "outcomes", "confidence": "Strongly supported",
        "title": "Most signees never reach the upper minors",
        "observed": (f"Of {f7['aa']['n']:,} players signed from 2015-16 to 2018-19, {pct(f7['aa']['rate'], 1)} reached Double-A and "
                     f"{pct(f7['mlb']['rate'], 1)} reached MLB within seven playable seasons. Counting the cancelled 2020 season as one of the "
                     f"seven gives {pct(f7c['aa']['rate'], 1)} and {pct(f7c['mlb']['rate'], 1)}."),
        "why": "Base rates are the starting point for any expectation about a signing class; the 2020 season makes them a range, not a point.",
        "next": "Internal grades at signing would show how much better than these base rates the organization's evaluations were.",
        "denominator": f"{f7['aa']['n']:,} players with seven completed seasons",
    })

    t = {r["bonus_group"]: r for r in n["tiers"] if r["outcome"] == "aa_5"}
    tc = {r["bonus_group"]: r for r in n["tiers_calendar"] if r["outcome"] == "aa_5"}
    low, top_t, nrep = t.get("$300K-$499K", {}), t.get("$2M+", {}), t.get("Not reported", {})
    f.append({
        "id": "bonus-gradient", "page": "outcomes", "confidence": "Strongly supported",
        "title": "Higher reported bonuses go with much higher development rates",
        "observed": (f"Double-A within five seasons rises from {pct(low.get('rate'))} for $300K-$499K bonuses (n={low.get('n')}) to "
                     f"{pct(top_t.get('rate'))} for $2M+ (n={top_t.get('n')}), versus {pct(nrep.get('rate'), 1)} for signings without a reported bonus "
                     f"(n={nrep.get('n'):,}; 2018-19 to 2021-22 classes). Counting 2020 as a season, the same groups are "
                     f"{pct(tc.get('$300K-$499K', {}).get('rate'))}, {pct(tc.get('$2M+', {}).get('rate'))} and {pct(tc.get('Not reported', {}).get('rate'), 1)}."),
        "why": "Price reflects consensus evaluation and also buys opportunity (higher-bonus players may get more chances); the gradient is an association, not proof that money causes development.",
        "next": "Separating evaluation quality from opportunity needs internal grades and playing-time decisions.",
        "denominator": f"{sum((r.get('n') or 0) for r in t.values()):,} players with five completed seasons",
    })

    pt = n["playing_time"]
    rk15, rp18 = pt["ranked_2015_18"], pt["reported_2018"]
    f.append({
        "id": "playing-time-source", "page": "outcomes", "confidence": "Suggestive",
        "title": "Public prominence marks a high-yield minority, not most future major leaguers",
        "observed": (f"Within each player's first seven seasons, ranked prospects ({pct(rk15['flagged_share_signings'], 1)} of the 2015-16 to 2018-19 "
                     f"classes) produced {pct(rk15['flagged_share_playing_time'])} of the classes' MLB playing time (95% interval "
                     f"{pct(rk15['flagged_share_ci_low'])}-{pct(rk15['flagged_share_ci_high'])}). In the 2018-19 class, the only one with complete "
                     f"$300K+ bonus lists and seven completed seasons, the {pct(rp18['flagged_share_signings'])} of signings with a reported bonus produced "
                     f"{pct(rp18['flagged_share_playing_time'])} ({pct(rp18['flagged_share_ci_low'])}-{pct(rp18['flagged_share_ci_high'])}). "
                     f"Removing the five largest contributors from either group moves the ranked share to "
                     f"{pct(rk15['flagged_share_without_its_top5'])}-{pct(rk15['flagged_share_without_others_top5'])}."),
        "why": "Per player, prominent signings reach the majors far more often, yet most eventual MLB playing time came from players with no public ranking or price at signing. Public information alone cannot identify most future major leaguers; whether clubs could identify them privately is not observable here.",
        "next": "Internal grades at signing would show whether those players were identifiable before they developed.",
        "denominator": f"{rk15['signings']:,} signings ({rk15['mlb_players']} with MLB playing time in-window); 2018-19 class: {rp18['signings']:,}",
    })

    coh, cohc = ({r["period_label"]: r for r in n[k]["aa_5"]} for k in ("by_cohort", "by_cohort_calendar"))
    early, late = ["2015-16", "2016-17"], ["2020-21", "2021-22"]

    def rng(d, keys, digits=0):
        vals = [d[k]["rate"] for k in keys if k in d]
        return f"{pct(min(vals), digits)}-{pct(max(vals), digits)}"

    age_e = sum(coh[k]["median_age_end"] for k in early) / 2
    age_l = sum(coh[k]["median_age_end"] for k in late) / 2
    f.append({
        "id": "cohort-comparison", "page": "outcomes", "confidence": "Inconclusive",
        "title": "Whether recent classes are developing more slowly depends on how 2020 is counted",
        "observed": (f"Skipping the cancelled 2020 season, Double-A within five seasons fell from {rng(coh, early)} (2015-16 and 2016-17 classes) "
                     f"to {rng(coh, late, 1)} (2020-21 and 2021-22). Counting 2020 as one of the five, the earlier classes reached "
                     f"{rng(cohc, early, 1)}, close to the recent classes. Players in the earlier classes were about a year older at the end of the "
                     f"skipped-season window (median age {age_e:.1f} vs. {age_l:.1f})."),
        "why": "Base rates for classes whose windows span 2020 are a range; comparisons across 2020 should not be read as a trend.",
        "next": "Internal records of 2020 development activity (alternate sites, instructional programs) would show how much that year counted.",
        "denominator": "7 signing classes with five completed seasons",
    })

    bm = {r["market"]: r for r in n["by_market"]["aa_5"]}
    cuba, dom = bm.get("Cuba", {}), bm.get("Dominican Republic", {})
    f.append({
        "id": "market-outcomes", "page": "outcomes", "confidence": "Suggestive",
        "title": "Market differences in outcomes describe who gets signed, not talent",
        "observed": (f"Cuban-born signees reached Double-A within five seasons at {pct(cuba.get('rate'))} (n={cuba.get('n')}) versus "
                     f"{pct(dom.get('rate'), 1)} for Dominican-born signees (n={dom.get('n'):,}). Cuban signees are older at signing, more often "
                     f"ranked, and many had professional experience in Cuba; public data cannot separate that selection from talent."),
        "why": "Market-level rates describe the players clubs chose to sign and must not be applied to individual players.",
        "next": "Internal data on evaluated-but-unsigned players is needed to compare markets on a like-for-like basis.",
        "denominator": "Players with five completed seasons, by birth country",
    })

    models = {(r["validation"], r["model"]): r for r in n["models"]}
    rt = models.get(("high_a_3_realtime", "signing_time"), {})
    aa = models.get(("aa_5_out_of_time", "signing_time"), {})
    ml = models.get(("mlb_7_out_of_time", "signing_time"), {})
    d = n["model_market_delta"]["aa_5_out_of_time"]
    f.append({
        "id": "modeling", "page": "report", "confidence": "Strongly supported",
        "title": "Public signing information separates groups but does not forecast individuals",
        "observed": (f"In the strict real-time test (High-A within three seasons, trained only on outcomes known when each test class signed), "
                     f"signing-time models ranked players better than chance (AUC {rt.get('auc', 0):.2f}) but did not beat a simple base rate "
                     f"(Brier skill {pct(rt.get('brier_skill'), 1)}); development rates shifted between classes. In out-of-time tests for longer windows, "
                     f"skill was {pct(aa.get('brier_skill'), 1)} (Double-A in five) and {pct(ml.get('brier_skill'), 1)} (MLB in seven). Adding market "
                     f"changed the Double-A Brier score by {d[0]:+.4f} (95% interval {d[1]:+.4f} to {d[2]:+.4f})."),
        "why": "A public-data prospect model would add little; any predictive edge would have to come from information clubs hold privately.",
        "next": "Re-run the same validation with internal grades at signing as inputs.",
        "denominator": "Chronological validation on later signing classes",
    })

    pdf = n["planner_default"]
    strat = {r["strategy"]: r for r in pdf["strategies"]}
    names = [m["name"] for m in pdf["markets"]]
    opt_days = strat["Optimized Scenario"]["days"]
    top_i = max(range(len(opt_days)), key=lambda i: opt_days[i])
    scale = {r["pool_scale"]: r for r in pdf["pool_scale"]}
    dr_i = names.index("Dominican Republic")
    f.append({
        "id": "planner-default", "page": "planner", "confidence": "Hypothetical scenario result",
        "title": "Under the default assumptions, extra effort goes where the most prospects remain unseen",
        "observed": (f"With {pdf['budget']} budget units ({sum(opt_days)} scout-days after market costs), the optimized scenario assigns "
                     f"{opt_days[top_i]} scout-days to {names[top_i]}, which has the largest assumed unseen pool; small markets get a few days each "
                     f"because their assumed pools are quickly covered. An equal split reaches {pct(strat['Equal Allocation']['relative_value'])} of the "
                     f"optimized modeled value. The answer depends heavily on the assumed overall pool size: if every pool were twice as large, "
                     f"the Dominican Republic would get {scale[2.0]['optimized_days'][dr_i]} scout-days instead of {opt_days[dr_i]}, and an equal split "
                     f"would reach {pct(scale[2.0]['equal_relative_value'])}."),
        "why": "The planner makes assumptions explicit and shows which ones drive the decision; here, beliefs about pool size and existing coverage matter most.",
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
