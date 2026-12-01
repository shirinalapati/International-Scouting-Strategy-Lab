"""Render the written reports from reports/numbers.json so every number matches the app.

    python scripts/build_reports.py        # writes reports/*.md (and the PDF via scripts/report_pdf.mjs)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
N = json.loads((ROOT / "reports" / "numbers.json").read_text())
LIVE = "https://shirinalapati.github.io/International-Scouting-Strategy-Lab/"
REPO = "https://github.com/shirinalapati/International-Scouting-Strategy-Lab"


def pct(x, d=0):
    return "n/a" if x is None else f"{100 * x:.{d}f}%"


def money(x):
    if x is None:
        return "n/a"
    return f"${x / 1e6:.2f}M".replace(".00M", "M") if x >= 1e6 else f"${x / 1e3:.0f}K"


def num(x):
    return f"{int(round(x)):,}"


def table(cols, rows):
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def get(rows, **kw):
    return next(r for r in rows if all(r.get(k) == v for k, v in kw.items()))


F = {f["id"]: f for f in N["findings"]}
f7 = {r["milestone"]: r for r in N["funnels"]["7"]}
f5 = {r["milestone"]: r for r in N["funnels"]["5"]}
f3 = {r["milestone"]: r for r in N["funnels"]["3"]}
conc = {r["market"]: r for r in N["market_concentration"]}
tg = {r["group"]: r for r in N["timing_by_group"]}
tiers = {(r["outcome"], r["bonus_group"]): r for r in N["tiers"]}
eff = {(r["outcome"], r["bonus_group"]): r for r in N["efficiency"]}
PT = N["playing_time"]
rk15, rp18 = PT["ranked_2015_18"], PT["reported_2018"]
rk15c = PT["ranked_2015_18_cal"]
f7c = {r["milestone"]: r for r in N["funnels_calendar"]["7"]}
f5c = {r["milestone"]: r for r in N["funnels_calendar"]["5"]}
f3c = {r["milestone"]: r for r in N["funnels_calendar"]["3"]}
tiers_c = {(r["outcome"], r["bonus_group"]): r for r in N["tiers_calendar"]}
models = {(r["validation"], r["model"]): r for r in N["models"]}
pdf = N["planner_default"]
strat = {s["strategy"]: s for s in pdf["strategies"]}
names = [m["name"] for m in pdf["markets"]]
early_cap = [r for r in N["debut_capture"] if r["debut_season"] <= 2015]
late_cap = [r for r in N["debut_capture"] if r["debut_season"] >= 2016]
sel = {(r["debut_season"], r["recorded"]): r for r in N["selection_check"]}
TIER_ORDER = ["$300K-$499K", "$500K-$999K", "$1M-$1.99M", "$2M+", "Not reported"]


def coverage_section() -> str:
    rows = [[r["period_label"], num(r["recorded_signings"]), pct(r["debut_capture_rate"], 1) if r["debut_capture_rate"] is not None else "–",
             r["coverage_class"], r["ranked_prospects_listed"], r["disclosed_bonuses"]] for r in N["coverage_by_period"]]
    return table(["Signing period", "Recorded signings", "Debut-class capture", "Coverage class", "Ranked prospects listed", "Ranked bonuses reported"], rows)


def research_report() -> str:
    ps = N["pool_share"]
    pool_lo = min(r["documented_share_of_pools"] for r in ps)
    pool_hi = max(r["documented_share_of_pools"] for r in ps)
    dr, ven, mex, cub = conc["Dominican Republic"], conc["Venezuela"], conc["Mexico"], conc["Cuba"]
    aa5 = {g: tiers[("aa_5", g)] for g in TIER_ORDER}
    mlb7 = {g: tiers[("mlb_7", g)] for g in TIER_ORDER}
    coh5 = {r["period_label"]: r for r in N["by_cohort"]["aa_5"]}
    coh7 = {r["period_label"]: r for r in N["by_cohort"]["mlb_7"]}
    bm5 = {r["market"]: r for r in N["by_market"]["aa_5"]}
    bm7 = {r["market"]: r for r in N["by_market"]["mlb_7"]}
    rt = models[("high_a_3_realtime", "signing_time")]
    rt_base = models[("high_a_3_realtime", "base")]
    aa = models[("aa_5_out_of_time", "signing_time")]
    aa_m = models[("aa_5_out_of_time", "signing_time_plus_market")]
    aa_p = models[("aa_5_out_of_time", "prominence")]
    ml = models[("mlb_7_out_of_time", "signing_time")]
    delta = N["model_market_delta"]["aa_5_out_of_time"]
    mc = pdf["monte_carlo"]
    sens = pdf["sensitivity"][:3]
    opt = strat["Optimized Scenario"]["days"]
    coh5c = {r["period_label"]: r for r in N["by_cohort_calendar"]["aa_5"]}
    coh7c = {r["period_label"]: r for r in N["by_cohort_calendar"]["mlb_7"]}
    scale = {r["pool_scale"]: r for r in pdf["pool_scale"]}
    large = [r for r in N["market_concentration"] if r["signings"] >= 200]
    org_distinct = [r for r in N["org_variation"]["aa_5"] if r["interval_excludes_overall"]]
    assoc = {r["term"]: r for r in N["association_aa5"]}

    def orr(key):
        r = next(v for k, v in assoc.items() if key in k)
        return f"{r['odds_ratio']:.2f} (95% CI {r['ci_low']:.2f}-{r['ci_high']:.2f})"

    ex = {e["name"]: e for e in N["examples"]}
    sel_rows = [[s, num(sel[(s, True)]["players"]), pct(sel[(s, True)]["reached_mlb"], 1), num(sel[(s, False)]["players"]),
                 pct(sel[(s, False)]["reached_mlb"], 1)] for s in range(2011, 2017) if (s, True) in sel and (s, False) in sel]

    return f"""# International Scouting Strategy Lab: Historical Acquisition Evidence and Decision-Making Under Uncertainty

*Independent research using public data. Data through {N['transactions_through']}; development outcomes through the 2026 season.*
*Live application: {LIVE} · Code and reproducible pipeline: {REPO}*

## 1. Executive summary

This project asks whether public international signing records and later development outcomes can inform international market research and the allocation of scouting effort. It assembles {num(N['analysis_signings'])} international amateur signings by MLB organizations from the 2015-16 signing period through November 2026 (the window in which public transaction records are demonstrably complete), links each to its professional record, and measures development over fixed follow-up windows.

What the public record supports:

- **Where clubs sign players.** The Dominican Republic ({pct(dr['share'])}) and Venezuela ({pct(ven['share'])}) account for {pct(dr['share'] + ven['share'])} of recorded signings; Venezuela's share rose from {pct(ven['share_2015_17'])} (2015-17) to {pct(ven['share_2024_26'])} (2024-26).
- **How concentrated spending is.** Publicly reported signings of about $300,000 or more, roughly a tenth of each class, account for at least {pct(pool_lo)}-{pct(pool_hi)} of league-wide initial bonus pools in every period from 2018-19 to 2026. Over those periods, {pct(tg['Reported $300K+ (unranked)']['opening_day_share'])} of those deals (and {pct(tg['Ranked Top 30/50']['opening_day_share'])} of ranked prospects') were completed on opening day, versus {pct(tg['Bonus not reported']['opening_day_share'])} of other signings.
- **Base rates, as a range.** Of {num(f7['aa']['n'])} players signed 2015-16 to 2018-19, {pct(f7c['aa']['rate'], 1)}-{pct(f7['aa']['rate'], 1)} reached Double-A and {pct(f7c['mlb']['rate'], 1)}-{pct(f7['mlb']['rate'], 1)} reached MLB within seven seasons; the range reflects whether the cancelled 2020 season counts as one of the seven.
- **Price and development move together, steeply.** Double-A within five seasons rises from {pct(aa5['$300K-$499K']['rate'])} for reported $300K-$499K bonuses to {pct(aa5['$2M+']['rate'])} for $2M+ versus {pct(aa5['Not reported']['rate'], 1)} for signings with no reported bonus (2018-19 to 2021-22 classes); the gradient holds under either 2020 convention.
- **Prominence marks a high-yield minority, not most future major leaguers.** Ranked prospects ({pct(rk15['flagged_share_signings'], 1)} of the 2015-16 to 2018-19 classes) produced {pct(rk15['flagged_share_playing_time'])} of those classes' MLB playing time within seven seasons (95% interval {pct(rk15['flagged_share_ci_low'])}-{pct(rk15['flagged_share_ci_high'])}); the other {pct(1 - rk15['flagged_share_signings'])} of signings produced the rest.
- **Public information does not forecast individuals.** In a strict real-time test, signing-time models ranked players better than chance (AUC {rt['auc']:.2f}) but did not beat a simple base rate (Brier skill {pct(rt['brier_skill'], 1)}); out-of-time skill for longer windows was at most {pct(max(aa['brier_skill'], ml['brier_skill']), 1)}. No predictive player model is used in the application.
- **Trends across 2020 are not established.** Whether recent classes are developing more slowly depends on how the cancelled 2020 season is counted.

What it does not support: claims that any market is undervalued, that a club's scouting was effective or ineffective, or that a particular country holds untapped talent. Public data contains no scouting hours, evaluated-but-unsigned players, internal grades or complete bonus records. The project therefore pairs the descriptive evidence with a transparent scouting-allocation planner whose inputs are explicit assumptions the user controls (default pool sizes and uncertainty levels are derived from public signing records; everything else is hypothetical).

## 2. Research motivation

International amateur free agency supplies a large share of every organization's talent pipeline, yet the market is opaque: most bonuses are never disclosed, evaluation happens years before players are eligible, and outcomes take five to ten years to observe. Organizations must decide where to send a limited number of scouts long before outcomes are known. The practical questions are (1) what the historical record can and cannot tell us, (2) where costs and outcomes point to questions worth investigating, and (3) how to reason about allocating scouting effort when the key quantities are unobserved.

## 3. International acquisition market context

- **Signing periods.** Through 2018-19, periods opened July 2 and closed June 15. The 2019-20 period opened July 2, 2019. Because of the pandemic, the period scheduled for July 2, 2020 opened January 15, 2021 and ran to December 15, 2021 (MLB's "2020-21" period); periods have opened January 15 since. No period opened in calendar 2020.
- **Bonus pools.** The 2012-16 collective bargaining agreement introduced pools with tax and signing-limit penalties for overages; the 2017-21 agreement made pools a hard cap, tradeable in increments, with bonuses of $10,000 or less exempt. Initial pools grew from {money(ps[0]['league_initial_pools'])} league-wide in 2018-19 to {money(ps[-1]['league_initial_pools'])} in 2026 (transcribed by club in `config/bonus_pools.csv`). Initial pools are not final pools: clubs can trade pool money, so remaining capacity cannot be computed from public data.
- **Minor league restructuring.** In 2021 the affiliated minor leagues were reduced to four full-season levels plus complex and Dominican Summer League play; short-season A and Rookie Advanced leagues were removed. This matters for milestone definitions (Section 7).
- **2026 context.** The collective bargaining agreement expires December 1, 2026. Public reporting in 2026 describes an MLB proposal for an international draft and a players' association counterproposal (November 2026) to penalize early agreements; neither is a rule. Every analysis here uses rules in force for the periods studied.

## 4. Related research

Kiley McDaniel's FanGraphs analysis "We Analyzed the Value of International Signing Bonus Money" (April 4, 2019) combined FanGraphs' bonus database (covering more than 90% of international signings, with undisclosed small bonuses estimated) with dollars-per-WAR and prospect asset values. It estimated that international signing classes have returned far more than their bonus and operating costs, and that an additional pool dollar under the hard cap returned about 650% after three years. It also noted that MLB records Mexican signings with $0 bonuses because payments flow to Mexican League clubs, which is consistent with the near-absence of Mexican players among reported bonuses here.

This project differs in four ways: it uses only openly accessible records and treats undisclosed bonuses as unknown rather than estimated; it does not convert outcomes into dollars or WAR and avoids return-on-investment framing; it compares development only over equal follow-up windows; and it focuses on market structure and on how scouting effort could be allocated. WAR from Baseball-Reference was not used because Sports Reference's terms prohibit building tools from its data without permission; MLB playing time (plate appearances plus batters faced) from the MLB Stats API serves as a transparent playing-time proxy.

## 5. Data sources and coverage

| Source | Used for |
|---|---|
| MLB Stats API transactions | Signing records (player id, club, date) |
| MLB Stats API people and statistics | Birth country and date, position, draft history, minor league and MLB statistics, MLB debut |
| MLB Stats API season rosters | Independent population of debutants for the coverage audit |
| MLB Pipeline international rankings (2012-2026) | Pre-period Top 30/50 lists (rank, player id) |
| MLB.com signing-day trackers (2014-2026) | Reported bonuses for ranked prospects; all other reported $300K+ signings from 2018-19 |
| MLB.com pool tables (2018-19 to 2026) | Initial pools by club |

**Scope.** First free-agent (non-major-league) contracts with an MLB organization for undrafted players born outside the Rule 4 draft jurisdictions, or born inside them and signed before 17.5 (international amateurs who lived abroad), aged 15.5-22 at signing. Mexican League clubs' own signings are excluded (the league has no MLB parent), as are established professionals from NPB and similar leagues. {num(N['all_signings'])} signings since July 2010 meet the scope rules.

**Coverage audit.** For each debut season, the share of internationally born, undrafted debutants with a recorded signing estimates how complete the transaction log is. Capture is {pct(min(r['capture_rate'] for r in late_cap), 1)}-{pct(max(r['capture_rate'] for r in late_cap), 1)} for every debut class from 2016 on but erratic before ({', '.join(f"{r['debut_season']}: {pct(r['capture_rate'])}" for r in early_cap)}).

![Coverage audit](figures/fig01_coverage.png)

The early records are not just incomplete; they are selected. In early debut classes, players with a recorded signing reached MLB far more often than debutants without one:

{table(["Debut season", "With recorded signing", "Reached MLB", "Without recorded signing", "Reached MLB"], sel_rows)}

**Decision:** analysis starts with the 2015-16 signing period (debut class of 2016). All {num(N['analysis_signings'])} signings in the window are linked to MLB player records by id.

{coverage_section()}

**Bonus disclosure.** {num(N['disclosed_bonuses'])} signings in the window ({pct(N['disclosed_bonuses'] / N['analysis_signings'])}) have a publicly reported bonus. From 2018-19 on, MLB.com signing-day trackers list ranked prospects and all other deals of roughly $300,000 or more agreed by the article date, so a missing figure most likely means a smaller bonus but is never imputed; before 2018-19 only ranked prospects' bonuses were listed. Reported bonuses are reported figures, not audited contract values.

## 6. Player identity resolution methodology

Transaction records and Pipeline rankings both carry MLB player ids, so linkage from signing to professional record is exact. Tracker entries without an embedded player link were matched in tiers: (1) link to the player page (exact); (2) same list year and rank with a name check (high); (3) unique name within the list year, or name plus club plus signing period against the transaction log (medium); (4) manually reviewed name variants with documented evidence (`config/manual_matches.csv`). Names are compared after removing accents, punctuation and generational suffixes, tolerating dropped middle or maternal names. Matching never relies on a name alone when another candidate is close.

Results: ranked-list tracker entries {', '.join(f'{k} {v}' for k, v in N['tracker_matching'].items())}; $300K+ list entries {', '.join(f'{k} {v}' for k, v in N['threshold_matching'].items())}. Unmatched and ambiguous entries stay in the audit table and are never used. Bonuses parsed from scouting-profile text agreed with tracker figures in only {pct(N['bio_validation']['agreement_rate'])} of {N['bio_validation']['overlap']} overlapping cases and are therefore excluded. A reported bonus is used only when the tracker's club matches the club in the transaction log (four reported deals were completed with a different club).

## 7. Outcome definitions

- **Levels.** One ladder across the 2021 restructuring: Rookie/DSL; Rookie Advanced or short-season A (before 2021); Single-A; High-A; Double-A; Triple-A; MLB. Only MLB-affiliated teams count. Single-A attainment is not comparable across eras (short-season leagues disappeared in 2021), so High-A and above are the primary milestones.
- **Follow-up.** Seasons after signing: July signings start the next season, January signings the same season. A rate "within H seasons" includes only players whose H-th season has been completed: {num(N['eligible']['3'])} players for three seasons, {num(N['eligible']['5'])} for five and {num(N['eligible']['7'])} for seven.
- **The cancelled 2020 season.** Two conventions are reported for the same players. *Skipped* (primary): every player gets the same number of seasons with games, but players whose window spans 2020 are about a year older at its end. *Counted*: ages align, but those players have one fewer season with games. Neither is neutral; any result that changes between them is reported as a range or as inconclusive. The 2019-20 class is also unusual: {pct(next(r for r in N['disclosure_by_period'] if r['period_label'] == '2019-20')['appeared'] / next(r for r in N['disclosure_by_period'] if r['period_label'] == '2019-20')['signings'])} of its signings ever appeared in an affiliated game (the share that never played is several times that of other classes), because no minor league games were played in its first season.
- **Pathway status.** Reached MLB; active (an affiliated game in 2025 or 2026); left affiliated ball (no affiliated game since 2024 or earlier); never appeared. Recent signings are "follow-up incomplete", never failures. Excluding players who never appeared changes the five-season Double-A rate from {pct(N['sensitivity_never_appeared']['aa_5']['all_rate'], 1)} to {pct(N['sensitivity_never_appeared']['aa_5']['appeared_rate'], 1)}.

## 8. Historical market findings

![Market composition](figures/fig02_market_share.png)

**Composition.** {F['market-composition']['observed']}

**Organization participation.** Each market is compared with what would happen if its signings were spread at random across 30 clubs (small markets look concentrated by chance alone):

{table(["Birth country (200+ signings)", "Signings", "Clubs signing", "Top-three club share", "Expected at random"], [[r['market'], num(r['signings']), r['organizations'], pct(r['top3_org_share']), pct(r['top3_random_benchmark'])] for r in large])}

{F['market-concentration']['observed']} This describes recorded acquisition activity, not scouting competition, and Mexican players bought from Mexican League clubs are not in the signing log.

**Spending and timing.** {F['pool-concentration']['observed']}

![Pool share](figures/fig03_pool_share.png)

![Timing](figures/fig04_timing.png)

Transaction dates show when deals were recorded, not when players were first evaluated or when agreements were reached; the timing pattern is consistent with widely reported early agreements but cannot date them.

**Reported prices.** Among reported $300K+ signings, the median reported bonus ranged from {money(min(r['median'] for r in N['bonus_by_period_all']))} to {money(max(r['median'] for r in N['bonus_by_period_all']))} by period. Cuban signees carried the highest median reported bonus ({money(get(N['bonus_by_market'], market='Cuba')['median'])}, n={get(N['bonus_by_market'], market='Cuba')['n']}).

## 9. Player development findings

![Funnel](figures/fig05_funnel.png)

Share reaching each level or higher (first value: 2020 skipped; second: 2020 counted as a season):

{table(["Level", "Within 3 seasons", "Within 5 seasons", "Within 7 seasons"], [[f7[m]['label'], f"{pct(f3[m]['rate'], 1)} / {pct(f3c[m]['rate'], 1)}", f"{pct(f5[m]['rate'], 1)} / {pct(f5c[m]['rate'], 1)}", f"{pct(f7[m]['rate'], 1)} / {pct(f7c[m]['rate'], 1)}"] for m in ['full_season', 'high_a', 'aa', 'aaa', 'mlb']])}

Different windows include different signing classes (seven seasons: 2015-16 to 2018-19 only), so rates are not comparable across columns.

Denominators: {num(f3['aa']['n'])} (3 seasons), {num(f5['aa']['n'])} (5) and {num(f7['aa']['n'])} (7).

**Signing classes.** {F['cohort-comparison']['observed']} For MLB within seven seasons, the 2015-16 class reached {pct(coh7['2015-16']['rate'], 1)} (2020 skipped) or {pct(coh7c['2015-16']['rate'], 1)} (counted), and the 2018-19 class {pct(coh7['2018-19']['rate'], 1)} or {pct(coh7c['2018-19']['rate'], 1)}. Conclusion: no trend across the 2020 gap is established.

![Cohorts](figures/fig07_cohorts.png)

**Age and position.** Within five seasons, players signed at 19-22 reached Double-A at {pct(get(N['by_age_aa5'], age_group='19-22')['rate'], 1)} versus {pct(get(N['by_age_aa5'], age_group='16')['rate'], 1)} at 16; position players at {pct(get(N['by_position_aa5'], position_group='Position player')['rate'], 1)} versus pitchers at {pct(get(N['by_position_aa5'], position_group='Pitcher')['rate'], 1)}. In a multivariable model (associations only; reference groups: age 16, position players, Dominican Republic, no reported bonus), odds ratios were {orr('[T.19-22]')} for signing at 19-22, {orr('[T.Pitcher]')} for pitchers, {orr('[T.Ranked')} for ranked prospects and {orr('[T.Reported')} for unranked signings with a reported $300K+ bonus (reported only from 2018-19, so that estimate rests on those classes).

**Markets.** {F['market-outcomes']['observed']} Adjusted for age, position, prominence and class, the Cuban odds ratio is still {orr('[T.Cuba]')}. That is consistent with selection of older, more experienced and more scrutinized signees, but public data cannot separate selection from talent.

![Market outcomes](figures/fig08_market_outcomes.png)

**Organizations.** After beta-binomial partial pooling, {len(org_distinct)} of 30 organizations ({', '.join(r['org'] for r in org_distinct)}) have five-season Double-A intervals that exclude the league rate. Organization differences mix signing strategy, development and promotion policy and cannot be separated publicly; no organization ranking is presented in the application.

**Time to milestones.** Discrete-time cumulative incidence curves (leaving affiliated ball as a competing event; active players censored) use all classes in the window and agree with the fixed-window rates; they are in `data/processed/cumulative_incidence_*.csv`.

## 10. Acquisition cost findings

![Bonus tiers](figures/fig06_bonus_tiers.png)

{table(["Reported bonus", "Double-A within 5 (2018-19 to 2021-22)", "n", "MLB within 7 (2015-16 to 2018-19)", "n"], [[g, pct(aa5[g]['rate']), num(aa5[g]['n']), pct(mlb7[g]['rate']), num(mlb7[g]['n'])] for g in TIER_ORDER])}

The gradient is steep and survives expressing bonuses relative to each period's average pool (Double-A rates {', '.join(f"{r['tier_adj']} {pct(r['rate'])}" for r in N['tiers_pool_adjusted_aa5'] if r['tier_adj'] not in ('Not reported', 'Below $300K (reported)'))}). It is an association: price reflects consensus evaluation and also buys opportunity.

**Reported bonus dollars per milestone (descriptive only).** This ratio is simply each tier's attainment rate divided by its price, it covers only players with reported bonuses, and it does not show that cheaper signings are more efficient (it ignores everyone below the reporting threshold and every non-bonus cost). Per $1M of reported bonus, $300K-$499K signings produced {eff[('aa_5', '$300K-$499K')]['milestones_per_million']:.2f} Double-A players (95% CI {eff[('aa_5', '$300K-$499K')]['per_million_ci_low']:.2f}-{eff[('aa_5', '$300K-$499K')]['per_million_ci_high']:.2f}) versus {eff[('aa_5', '$2M+')]['milestones_per_million']:.2f} for $2M+ ({eff[('aa_5', '$2M+')]['per_million_ci_low']:.2f}-{eff[('aa_5', '$2M+')]['per_million_ci_high']:.2f}): reported bonus dollars per Double-A player were {money(eff[('aa_5', '$300K-$499K')]['bonus_per_milestone'])} versus {money(eff[('aa_5', '$2M+')]['bonus_per_milestone'])}. These figures ignore scouting, development, salary and opportunity costs and the value of trades, and they compare only players with reported bonuses.

**Where MLB playing time came from.** Playing time is measured inside each player's seven-season window, and definitions are held constant: ranking status is defined the same way every year, while "reported bonus" is consistent only in the 2018-19 class. {F['playing-time-source']['observed']} Counting 2020 as a season, the ranked share is {pct(rk15c['flagged_share_playing_time'])}. Ranked prospects reached MLB far more often per player ({rk15['flagged_mlb_players']} of {rk15['flagged_signings']}) than other signings ({rk15['mlb_players'] - rk15['flagged_mlb_players']} of {num(rk15['signings'] - rk15['flagged_signings'])}), so this is a statement about where public information stops, not about which players are undervalued. Within the 2018-19 class the interval is wide ({rp18['mlb_players']} players with MLB time), and removing that class's five largest reported-bonus contributors drops the reported share to {pct(rp18['flagged_share_without_its_top5'])}.

**Examples.** {ex['Vladimir Guerrero Jr.']['name']} ({money(ex['Vladimir Guerrero Jr.']['bonus_usd'])}, 2015) became an MLB regular; {ex['Elly De La Cruz']['name']} signed for {money(ex['Elly De La Cruz']['bonus_usd'])} in 2018 according to MLB.com and debuted in 2023; {ex['Bayron Lora']['name']} ({money(ex['Bayron Lora']['bonus_usd'])}, 2019) has not appeared in an affiliated game since 2021; {ex['Leo De Vries']['name']} ({money(ex['Leo De Vries']['bonus_usd'])}, 2024) reached Double-A in 2025 and remains unresolved.

## 11. Statistical validation

Regularized logistic models used only signing-time information (age, position, birth-country market, Pipeline ranking, reported bonus, opening-day signing). Preprocessing and regularization strength were fit on training data only.

{table(["Validation", "Model", "Test players", "AUC", "Brier skill vs. base rate"], [[v, m, num(models[(v, m)]['n']), f"{models[(v, m)]['auc']:.3f}", pct(models[(v, m)]['brier_skill'], 1)] for v in ['high_a_3_realtime', 'aa_5_out_of_time', 'mlb_7_out_of_time'] for m in ['base', 'prominence', 'signing_time', 'signing_time_plus_market']])}

- **Real-time design (High-A within three seasons).** For each test class, training used only players whose outcome window had closed before that class's signing period opened. This is the primary test. The model ranked players reasonably (AUC {rt['auc']:.2f}) but its Brier skill was {pct(rt['brier_skill'], 1)}: it predicted {pct(rt['mean_pred'], 1)} would reach High-A when {pct(rt['observed_rate'], 1)} did. The base rate itself shifted between the training and test classes, partly because training windows span the cancelled 2020 season. The meaning of "bonus reported" also changes in 2018-19, when $300K+ lists begin.
- **Out-of-time designs (Double-A within five, MLB within seven).** Forward-chained by class; long-horizon labels would not have been available in real time, so these test stability across classes. Brier skill was {pct(aa['brier_skill'], 1)} and {pct(ml['brier_skill'], 1)}; prominence alone (ranking and bonus) achieved {pct(aa_p['brier_skill'], 1)} for Double-A.
- **Market increment.** Adding market changed the pooled Double-A Brier score by {delta[0]:+.4f} (bootstrap 95% CI {delta[1]:+.4f} to {delta[2]:+.4f}), within noise.

**Admission decision.** The models are not used in the application: they add little over base rates and prominence, and their calibration depends on base rates that drift.

![Calibration](figures/fig09_calibration.png)

## 12. Scouting resource allocation formulation

Each market *m* has an assumed pool of N evaluation-worthy prospects per period, an assumed share f already covered, and an uncertainty level u (0, 0.5 or 1). Each scout-day evaluates r prospects drawn at random, so additional days find new players with diminishing returns:

U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r·x / N_m)),  v_m = 1 + β·u_m

maximize Σ U_m(x_m) subject to Σ c_m·x_m ≤ B and L_m ≤ x_m ≤ H_m, with x_m integer scout-days.

β expresses how much the decision-maker values learning about less-understood markets; c is the relative cost of a scout-day. Utility is in "information value" units (value-weighted unseen prospects that get evaluated), never WAR, dollars or probabilities; the objective does not model talent yield, price, signability or timing. The optimized plan is the exact integer optimum by dynamic programming over 0.05-day budget units, verified against exhaustive enumeration; four rule-based strategies (equal; established-market emphasis ∝ N·f; exploration emphasis ∝ N·(1−f)·(0.5+u); balanced) are scored with the same objective. Defaults: pool sizes proportional to each market's share of recorded signings (2020-21 to 2026) scaled to a total of 1,000 prospects, and uncertainty from the thinness of the public record; both derive from public signing records, which show where clubs sign players rather than where talent is. Coverage, costs, the 1,000 total, r = {pdf['r']} and β = {pdf['beta']} are purely hypothetical.

## 13. Scenario analysis and sensitivity results

Under the default scenario ({pdf['budget']} budget units), the optimized plan allocates {', '.join(f'{n} {d}' for n, d in zip(names, opt))} scout-days. Relative modeled value: {', '.join(f"{k} {pct(v['relative_value'])}" for k, v in strat.items())}.

![Planner](figures/fig10_planner.png)

**The overall pool size matters most.** The default total of 1,000 evaluation-worthy prospects per period is an assumption. Scaling every pool changes the plan:

{table(["All pools scaled by", "Total prospects", "Optimized scout-days (" + ", ".join(names) + ")", "Equal split, share of optimized value", "Balanced rule"], [[f"×{r['pool_scale']:g}", num(r['pool_total']), ", ".join(str(d) for d in r['optimized_days']), pct(r['equal_relative_value']), pct(r['balanced_relative_value'])] for r in pdf['pool_scale']])}

With small pools relative to scouting capacity, small markets saturate after a few days and effort concentrates where large pools remain unseen; with large pools, extra days keep finding new players everywhere and effort shifts toward less-covered markets (at ×4 the Dominican Republic receives {scale[4.0]['optimized_days'][names.index('Dominican Republic')]} scout-days).

Across {num(mc['draws'])} perturbed scenarios (overall pool size varied by a common factor, each pool by its uncertainty level, coverage shifted a level 30% of the time, costs ±10%, evaluation rate ±20%), the median reallocation was {pct(mc['median_reallocation_share'])} of the budget ("{mc['robustness_label'].lower()}"). The most influential single assumptions were: {'; '.join(f"{s['market']}: {s['change']} ({s['days_moved']} scout-days move)" for s in sens)}. The decision is therefore most sensitive to beliefs about pool size and existing coverage, which are exactly the quantities public data cannot measure.

## 14. Practical scouting implications

1. **Use public base rates as ranges, not forecasts.** About one in six to one in five signees reaches Double-A within seven seasons, depending on how 2020 is counted; whether recent classes are developing more slowly is not established.
2. **Treat public price as a strong but partial signal.** The top of the market is well identified publicly and completed by opening day, but most eventual MLB playing time came from players with no public ranking or price. Public information alone cannot single out most future major leaguers; whether private scouting could is a question for internal data, not something this project shows.
3. **Do not read country rates as talent maps.** Market differences describe who gets signed.
4. **Make allocation assumptions explicit.** The planner shows that the answer hinges on pool-size and coverage beliefs; measuring those internally is worth more than refining public-data models.

## 15. Limitations

- No scouting hours, evaluations, unsigned players, internal grades or full bonus records; absence from the record is not absence of talent.
- Birth country stands in for signing market (they differ for some players).
- Reported bonuses exist for about one signing in ten; "no reported bonus" includes some large later-period deals.
- Transaction dates are recording dates, not evaluation or agreement dates.
- Mexican players purchased from Mexican League clubs are not captured as signings.
- Outcomes combine selection, opportunity and organization policy; nothing here is causal.
- MLB playing time is a proxy for contribution, not a value measure.

## 16. Opportunities for future work with internal organizational data

With internal records, each hypothetical planner input becomes estimable: prospect pools from registered and evaluated players by market; existing coverage from scout-day and report logs; evaluations per scout-day from trip records; the value of information from how often re-evaluations changed grades or decisions; and costs from actual travel and evaluation spending. Evaluated-but-unsigned players would make like-for-like market comparisons possible, internal grades at signing would show how much private evaluations improve on public base rates, and evaluation timestamps would show when decisions are effectively made. `docs/internal_data_schema.md` specifies the expected tables.

## 17. Conclusion

Public records are sufficient to describe where international amateurs are signed, how concentrated reported spending is, and what fraction of signees develop over fair follow-up windows. They are not sufficient to identify undervalued markets or to forecast individual players. The most useful public-data contribution is therefore a clear statement of base rates and uncertainty, plus a transparent framework that turns the unobserved quantities (coverage, pool size, the value of another look) into explicit assumptions an organization can replace with its own data.

## 18. References

- MLB Stats API (statsapi.mlb.com): transactions, people, statistics, season rosters. Used for non-commercial research under MLB Advanced Media's posted terms.
- MLB Pipeline international prospect rankings, 2012-2026: https://www.mlb.com/milb/prospects/2026/international/
- MLB.com signing-day trackers, 2014-2026 (URLs in `research/acquisition/signing_articles.py`), e.g. https://www.mlb.com/news/mlb-international-prospects-signing-day-2026
- MLB.com, "International signing bonus pools for 2018-19": https://www.mlb.com/news/international-signing-bonus-pools-for-2018-19-c303722864
- MLB.com, "International Amateur Free Agency & Bonus Pool Money" (glossary): https://www.mlb.com/glossary/transactions/international-amateur-free-agency-bonus-pool-money
- MLB.com, "How the Reds scouted top prospect Elly De La Cruz" (June 11, 2023): https://www.mlb.com/news/how-the-reds-scouted-top-prospect-elly-de-la-cruz
- McDaniel, K. "We Analyzed the Value of International Signing Bonus Money." FanGraphs, April 4, 2019: https://blogs.fangraphs.com/we-analyzed-the-value-of-international-signing-bonus-money/
- Chadwick Baseball Bureau register (ODC-By), considered for alternative identifiers: https://github.com/chadwickbureau/register
- Collective bargaining context (2026 proposals): contemporaneous news reporting, November 2026.

*This report has not been peer reviewed or published by an academic institution.*
"""


def data_quality_report() -> str:
    rows = [[r["rule"], num(r["excluded"]), num(r["remaining"])] for r in N["scope_audit"]]
    disc = [[r["period_label"], num(r["signings"]), num(r["ranked"]), num(r["bonus_reported"]), pct(r["bonus_reported_share"], 1),
             num(r["appeared"])] for r in N["disclosure_by_period"]]
    rep = [[r["group"], num(r["n"]), f"{r['median_age']:.1f}", pct(r["share_pitchers"]), pct(r["share_dr"]), pct(r["share_ven"]),
            pct(r["share_cuba"], 1), pct(r["share_opening_day"])] for r in N["representativeness"]]
    cap = [[r["debut_season"], num(r["international_debutants"]), num(r["with_recorded_signing"]), pct(r["capture_rate"], 1)] for r in N["debut_capture"]]
    lists = [[r["list_year"], r["n"], r["on_list"], r["disclosed"], r["in_scope"]] for r in N["ranked_lists"]]
    return f"""# Data quality and selection-bias report

Generated {N['generated']} from `reports/numbers.json`. All counts refer to the in-scope population defined in `research/cleaning/signings.py`.

## Scope filters

{table(['Rule', 'Excluded', 'Remaining'], rows)}

## Independent completeness check (transaction log vs. debutants)

Internationally born, undrafted players by debut season and the share with a recorded signing. Debut seasons 2016 onward correspond to the analysis window.

{table(['Debut season', 'International debutants', 'With recorded signing', 'Capture rate'], cap)}

Selection in early years: debutants with a recorded signing reached MLB two to nine times as often as those without (see the research report, Section 5). Conclusion: 2010-11 to 2014-15 records are partial and skewed toward eventual major leaguers and are excluded from analysis.

## Cohort-by-source coverage (analysis window and earlier periods)

{coverage_section()}

## Disclosure and linkage by period (all in-scope signings)

{table(['Period', 'Signings', 'Ranked', 'Bonus reported', 'Reported share', 'Appeared in affiliated games'], disc)}

Every in-scope signing is linked to an MLB player record by id (linkage rate 100% by construction); outcome data availability is reflected in "appeared".

## Is the bonus-disclosed subset representative? (periods with $300K+ lists)

{table(['Group', 'n', 'Median age', 'Pitchers', 'Dominican Rep.', 'Venezuela', 'Cuba', 'Signed opening day'], rep)}

The reported subset is younger at signing, more often position players, more often Cuban and overwhelmingly signed on opening day. Findings based on reported bonuses describe that population, not all signings.

## Ranked-prospect lists

{table(['List year', 'Prospects (incl. tracker-only)', 'On archived list', 'Bonus used in analysis', 'In signing scope'], lists)}

## Matching quality

- Ranked-list tracker entries: {', '.join(f'{k} {v}' for k, v in N['tracker_matching'].items())}.
- $300K+ list entries: {', '.join(f'{k} {v}' for k, v in N['threshold_matching'].items())}.
- Profile-text bonus extraction agreed with trackers in {pct(N['bio_validation']['agreement_rate'])} of {N['bio_validation']['overlap']} overlapping cases; not used.
- Three tracker amounts with malformed digit grouping (e.g. "$300,0000") were excluded rather than guessed; one ("$1,100.000") was corrected to $1,100,000 with the original text retained.

## Automated validation

`tests/test_data_quality.py` checks: one record per player and transaction; no zero or missing-as-zero bonuses; valid signing ages and dates; milestone chronology; recent cohorts never counted as failures; denominators equal eligibility counts; monotone milestone funnels; organization and market assignment; no outcome variables among model features; findings text matches computed numbers; app data matches the research outputs; and spot checks of independently verifiable players (a high-profile signing and lesser-known players).

## Remaining limitations

Birth country is a proxy for signing market; the transaction log omits Mexican League purchases; reported bonuses are reported, not audited; and later-period deals are under-represented in bonus lists.
"""


def validation_report() -> str:
    folds = []
    for key, rows in N["model_folds"].items():
        for r in rows:
            if r["model"] in ("base", "signing_time"):
                folds.append([key, r["test_period"], r["train_periods"], r["model"], num(r["n"]), f"{r['auc']:.3f}" if r["auc"] else "–",
                              pct(r["brier_skill"], 1), pct(r["mean_pred"], 1), pct(r["observed_rate"], 1)])
    cal = [[f"{r['mean_pred']:.3f}", f"{r['observed']:.3f}", num(r["n"])] for r in N["model_calibration"]["aa_5_out_of_time"]]
    return f"""# Validation report

Generated {N['generated']}.

## Predictive models (Module D)

Fold-level results (base rate vs. signing-time model). Real-time folds train only on outcomes that were observable when the test class's signing period opened.

{table(['Validation', 'Test period', 'Training periods', 'Model', 'n', 'AUC', 'Brier skill', 'Mean predicted', 'Observed'], folds)}

Market increment (Brier difference with minus without market; negative favors market): {', '.join(f"{k}: {v[0]:+.4f} (95% CI {v[1]:+.4f} to {v[2]:+.4f})" for k, v in N['model_market_delta'].items())}.

Calibration (Double-A within five seasons, out-of-time):

{table(['Mean predicted', 'Observed', 'n'], cal)}

Decision: models are not admitted to the application (small skill gains; base-rate drift).

## Optimization (Module E)

- `tests/test_optimizer.py` (Python): exact solver equals exhaustive enumeration on 150 random small problems; fast solver within 2% (mean under 0.2%) of the exact optimum on realistic problems; budgets never exceeded; bounds and non-negativity respected; infeasible minimums reported; identical markets treated identically; modeled value never decreases with budget; the optimized plan weakly dominates every rule-based strategy under the shared objective; Monte Carlo reproducible with a seed; extreme inputs handled.
- `app/src/lib/optimizer.test.ts` (TypeScript): the browser implementation reproduces the Python reference on 26 exported cases (exact optimum values, fast-solver allocations and every rule-based strategy), plus the same invariants.

## Frontend

`app/e2e/app.spec.ts` (Playwright, desktop and mobile): primary navigation, direct navigation and refresh on every route, filters, chart view toggles, tooltips on keyboard focus, table views, empty states, player search/sort/filter/pagination, recent signings never labeled failures, planner budget/strategy/assumption changes, reset, infeasible scenarios, repository and report links, no horizontal overflow and no console errors.
"""


def readme() -> str:
    dr, ven = conc["Dominican Republic"], conc["Venezuela"]
    ps = N["pool_share"]
    aa5 = {g: tiers[("aa_5", g)] for g in TIER_ORDER}
    aa = models[("aa_5_out_of_time", "signing_time")]
    rt = models[("high_a_3_realtime", "signing_time")]
    mc = pdf["monte_carlo"]
    opt = strat["Optimized Scenario"]["days"]
    top_i = max(range(len(opt)), key=lambda i: opt[i])
    return f"""# International Scouting Strategy Lab

**Understanding international talent markets, player development, and scouting resource allocation.**

**Live application:** {LIVE}
**Research report:** [reports/research_report.md](reports/research_report.md) · [PDF](reports/research_report.pdf)

## The baseball problem

Every MLB organization signs dozens of international amateurs each year, most of them 16 or 17 years old, in a market where bonuses are mostly undisclosed, evaluations happen years before players are eligible, and outcomes take five to ten years to observe. Clubs still have to decide where to send a limited number of scouts. This project asks:

**Can publicly available international signing information and subsequent player development outcomes inform international market research and the strategic allocation of scouting resources?**

1. What can we learn from historical international player acquisitions?
2. Where do historical acquisition costs and developmental outcomes suggest opportunities for further investigation?
3. How could a baseball organization strategically allocate limited scouting resources under uncertainty?

The contribution is a defensible public dataset of {num(N['analysis_signings'])} international amateur signings (2015-16 to 2026) audited for completeness and selection bias, outcome comparisons over fixed follow-up windows (reported both ways around the cancelled 2020 season), and a transparent scouting-allocation planner that separates public evidence from explicit assumptions.

## Key findings

| Finding | Evidence | Confidence |
|---|---|---|
| Two countries supply most recorded signings | {F['market-composition']['observed']} | Strongly supported |
| Most pool money goes to a small group of opening-day deals | {F['pool-concentration']['observed']} | Strongly supported (lower bound) |
| Most signees never reach the upper minors | {F['funnel']['observed']} | Strongly supported (a range, because of 2020) |
| Higher reported bonuses go with much higher development rates | {F['bonus-gradient']['observed']} | Strongly supported (association) |
| Public prominence marks a high-yield minority, not most future major leaguers | Ranked prospects ({pct(rk15['flagged_share_signings'], 1)} of 2015-16 to 2018-19 signings) produced {pct(rk15['flagged_share_playing_time'])} of those classes' MLB playing time within seven seasons (95% interval {pct(rk15['flagged_share_ci_low'])}-{pct(rk15['flagged_share_ci_high'])}). | Suggestive |
| Whether recent classes develop more slowly depends on how 2020 is counted | {F['cohort-comparison']['observed']} | Inconclusive |
| Public information does not forecast individuals | Real-time test: AUC {rt['auc']:.2f}, Brier skill {pct(rt['brier_skill'], 1)} vs. a base rate; out-of-time skill at most {pct(aa['brier_skill'], 1)} | Strongly supported (no predictive model shipped) |
| Planner (hypothetical default scenario) | With {pdf['budget']} budget units ({sum(opt)} scout-days after market costs), the optimized plan gives {opt[top_i]} scout-days to {names[top_i]}; equal split reaches {pct(strat['Equal Allocation']['relative_value'])} of modeled value; the plan changes substantially if the assumed total pool size changes | Hypothetical scenario result |

What the public data does **not** support: claims that any market is undervalued, that a club's scouting was effective, or that a country holds untapped talent.

## The application

Three sections, plus a methodology page:

- **Market Overview** — recorded signings by birth country and over time, reported bonuses (median and spread, share of initial pools), signing timing and organization participation; every view responds to the same period, organization and position filters.
- **Player Outcomes** — milestone attainment over equal windows (High-A in 3 seasons, Double-A in 5, MLB in 7), outcomes by reported bonus and birth country with 95% intervals, a searchable player explorer and four documented examples.
- **Scouting Planner** — allocate a scouting budget across seven markets under your own assumptions (prospect pool, existing coverage, uncertainty, cost), compare five strategies on one objective, and see robustness and the most influential assumptions.

![Market Overview](reports/figures/app/market-desktop.png)
![Player Outcomes](reports/figures/app/outcomes-desktop.png)
![Scouting Planner](reports/figures/app/planner-desktop.png)

## Data sources

| Source | Used for |
|---|---|
| [MLB Stats API](https://statsapi.mlb.com/api/v1/sports) transactions, people, statistics, season rosters | Signing records, biographies, minor league and MLB outcomes, coverage audit |
| [MLB Pipeline international prospect rankings](https://www.mlb.com/milb/prospects/2026/international/) | Pre-period Top 30/50 lists (2012-2026) |
| MLB.com signing-day trackers (2014-2026) | Reported bonuses: ranked prospects, plus all other reported $300K+ signings from 2018-19 |
| MLB.com bonus pool tables (2018-19 to 2026) | Initial pools by club ([config/bonus_pools.csv](config/bonus_pools.csv)) |
| [McDaniel, FanGraphs (2019)](https://blogs.fangraphs.com/we-analyzed-the-value-of-international-signing-bonus-money/) | Related research (bonus value via dollars-per-WAR) |

Baseball-Reference WAR was not used (Sports Reference's terms prohibit building tools from its data without permission); paywalled sources were not accessed. See [data/README.md](data/README.md) for provenance, usage terms and the data dictionary.

## Methodology overview

- **Population.** First free-agent contracts with an MLB organization for undrafted international amateurs aged 15.5-22 (players born in draft jurisdictions included only if signed before 17.5); Mexican League clubs' own signings and established professionals excluded. {num(N['all_signings'])} signings since July 2010 meet the scope rules.
- **Coverage audit first.** Transaction-log capture of internationally born debutants is 98-99% from the 2016 debut class on but erratic and skewed toward eventual major leaguers before, so analysis starts with the 2015-16 signing period ([data quality report](reports/data_quality_report.md)).
- **Identity resolution.** Signings and rankings carry MLB player ids (exact linkage); tracker bonuses are matched by rank and name, unique names, or name + club + period, with reviewed name variants documented. Missing bonuses are never zero.
- **Fair outcomes.** Milestones counted in seasons after signing, with the cancelled 2020 season either skipped or counted (both reported; results that depend on the choice are shown as ranges or marked inconclusive); only players with a completed window enter a denominator; levels mapped across the 2021 restructuring; Wilson intervals; groups under 30 suppressed; MLB playing time measured within a fixed seven-season window.
- **Modeling.** Regularized logistic models with signing-time features only, validated chronologically (including a strict real-time design); not admitted to the app ([validation report](reports/validation_report.md)).

## Data limitations

No scouting hours, evaluations, unsigned players, internal grades or full bonus records are public. Birth country stands in for signing market. Reported bonuses cover about one signing in ten (recent periods), and "no reported bonus" includes some large later-period deals. Transaction dates are recording dates, not agreement dates. Players purchased from Mexican League clubs are not captured. Nothing here is causal.

## Scouting Planner: how it works

Each market has an assumed prospect pool N, an assumed share f already covered, and an uncertainty level u. Each scout-day evaluates r prospects at random, so additional days find new players with diminishing returns:

```
U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r · x / N_m)),   v_m = 1 + β · u_m
maximize Σ U_m(x_m)   subject to   Σ c_m · x_m ≤ B,   L_m ≤ x_m ≤ H_m,   x_m integer
```

The optimized plan is the exact integer optimum (dynamic programming), checked against exhaustive enumeration and reproduced identically by the browser implementation. Rule-based strategies are scored with the same objective, and 300 perturbed scenarios show how stable the recommendation is. Outputs are modeled information value, not WAR, dollars or probabilities. [docs/internal_data_schema.md](docs/internal_data_schema.md) explains how an organization could replace each assumption with internal data.

## Technology

Python (pandas, NumPy, SciPy, scikit-learn, statsmodels, matplotlib, PyArrow, pytest) for the research pipeline; React, TypeScript and Vite with hand-built SVG charts (d3-scale / d3-shape) for the application; Vitest and Playwright for tests; GitHub Pages for hosting. No backend, database or API keys.

## Repository layout

```
config/          project settings, bonus pools, reviewed name matches
research/        acquisition, cleaning, matching, analysis, modeling, optimization, export
scripts/         run_pipeline.py, fetch_outcomes.py, build_reports.py, fixtures and pool tables
data/            README (provenance + dictionary), sample/, processed/ (aggregates)
reports/         research report (md + pdf), data quality and validation reports, figures
docs/            internal data schema
tests/           pytest: units, optimizer, data quality
app/             React application, Vitest unit tests, Playwright end-to-end tests
```

## Run it locally

```bash
# research pipeline (Python 3.11+)
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python scripts/run_pipeline.py          # downloads (cached), builds, analyzes, exports app data (~15 min first run)
python scripts/build_reports.py          # regenerates the written reports from reports/numbers.json
pytest                                   # unit, optimizer and data-quality tests

# application (Node 20+)
cd app
npm install
npm run dev                              # http://localhost:5173/International-Scouting-Strategy-Lab/
npm test                                 # optimizer parity tests (Vitest)
npm run build && npx playwright test     # production build + end-to-end tests
```

**Updating the data:** rerun `python scripts/run_pipeline.py`. Responses are cached on disk; only new transaction months (refreshed weekly while recent) and newly added players are requested. Then run `python scripts/export_optimizer_fixtures.py`, `python scripts/build_reports.py`, and rebuild the app.

## License

Code, documentation and figures: [MIT](LICENSE). Third-party data remains subject to its owners' terms (MLB Advanced Media for MLB Stats API and MLB.com content); raw source data is not redistributed. Independent research; not affiliated with MLB or any club.
"""


def main() -> None:
    (ROOT / "README.md").write_text(readme())
    (ROOT / "reports" / "research_report.md").write_text(research_report())
    (ROOT / "reports" / "data_quality_report.md").write_text(data_quality_report())
    (ROOT / "reports" / "validation_report.md").write_text(validation_report())
    print("wrote reports/research_report.md, data_quality_report.md, validation_report.md")


if __name__ == "__main__":
    main()
