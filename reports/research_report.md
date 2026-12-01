# International Scouting Strategy Lab: Historical Acquisition Evidence and Decision-Making Under Uncertainty

*Independent research using public data. Data through 2026-11-30; development outcomes through the 2026 season.*
*Live application: https://shirinalapati.github.io/International-Scouting-Strategy-Lab/ · Code and reproducible pipeline: https://github.com/shirinalapati/International-Scouting-Strategy-Lab*

## 1. Executive summary

This project asks whether public international signing records and later development outcomes can inform international market research and the allocation of scouting effort. It assembles 10,817 international amateur signings by MLB organizations from the 2015-16 signing period through November 2026 (the window in which public transaction records are demonstrably complete), links each to its professional record, and measures development over fixed follow-up windows.

What the public record supports:

- **Where clubs sign players.** The Dominican Republic (49%) and Venezuela (35%) account for 84% of recorded signings; Venezuela's share rose from 31% (2015-17) to 38% (2024-26).
- **How concentrated spending is.** Publicly reported signings of about $300,000 or more, roughly a tenth of each class, account for at least 50%-71% of league-wide initial bonus pools in every period from 2018-19 to 2026. Over those periods, 92% of those deals (and 86% of ranked prospects') were completed on opening day, versus 41% of other signings.
- **Base rates, as a range.** Of 3,941 players signed 2015-16 to 2018-19, 17.3%-18.2% reached Double-A and 4.2%-5.0% reached MLB within seven seasons; the range reflects whether the cancelled 2020 season counts as one of the seven.
- **Price and development move together, steeply.** Double-A within five seasons rises from 15% for reported $300K-$499K bonuses to 49% for $2M+ versus 9.4% for signings with no reported bonus (2018-19 to 2021-22 classes); the gradient holds under either 2020 convention.
- **Prominence marks a high-yield minority, not most future major leaguers.** Ranked prospects (3.2% of the 2015-16 to 2018-19 classes) produced 30% of those classes' MLB playing time within seven seasons (95% interval 19%-41%); the other 97% of signings produced the rest.
- **Public information does not forecast individuals.** In a strict real-time test, signing-time models ranked players better than chance (AUC 0.67) but did not beat a simple base rate (Brier skill -1.0%); out-of-time skill for longer windows was at most 2.9%. No predictive player model is used in the application.
- **Trends across 2020 are not established.** Whether recent classes are developing more slowly depends on how the cancelled 2020 season is counted.

What it does not support: claims that any market is undervalued, that a club's scouting was effective or ineffective, or that a particular country holds untapped talent. Public data contains no scouting hours, evaluated-but-unsigned players, internal grades or complete bonus records. The project therefore pairs the descriptive evidence with a transparent scouting-allocation planner whose inputs are explicit assumptions the user controls (default pool sizes and uncertainty levels are derived from public signing records; everything else is hypothetical).

## 2. Research motivation

International amateur free agency supplies a large share of every organization's talent pipeline, yet the market is opaque: most bonuses are never disclosed, evaluation happens years before players are eligible, and outcomes take five to ten years to observe. Organizations must decide where to send a limited number of scouts long before outcomes are known. The practical questions are (1) what the historical record can and cannot tell us, (2) where costs and outcomes point to questions worth investigating, and (3) how to reason about allocating scouting effort when the key quantities are unobserved.

## 3. International acquisition market context

- **Signing periods.** Through 2018-19, periods opened July 2 and closed June 15. The 2019-20 period opened July 2, 2019. Because of the pandemic, the period scheduled for July 2, 2020 opened January 15, 2021 and ran to December 15, 2021 (MLB's "2020-21" period); periods have opened January 15 since. No period opened in calendar 2020.
- **Bonus pools.** The 2012-16 collective bargaining agreement introduced pools with tax and signing-limit penalties for overages; the 2017-21 agreement made pools a hard cap, tradeable in increments, with bonuses of $10,000 or less exempt. Initial pools grew from $158.39M league-wide in 2018-19 to $208.11M in 2026 (transcribed by club in `config/bonus_pools.csv`). Initial pools are not final pools: clubs can trade pool money, so remaining capacity cannot be computed from public data.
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

**Scope.** First free-agent (non-major-league) contracts with an MLB organization for undrafted players born outside the Rule 4 draft jurisdictions, or born inside them and signed before 17.5 (international amateurs who lived abroad), aged 15.5-22 at signing. Mexican League clubs' own signings are excluded (the league has no MLB parent), as are established professionals from NPB and similar leagues. 13,499 signings since July 2010 meet the scope rules.

**Coverage audit.** For each debut season, the share of internationally born, undrafted debutants with a recorded signing estimates how complete the transaction log is. Capture is 97.5%-99.7% for every debut class from 2016 on but erratic before (2011: 51%, 2012: 92%, 2013: 46%, 2014: 80%, 2015: 69%).

![Coverage audit](figures/fig01_coverage.png)

The early records are not just incomplete; they are selected. In early debut classes, players with a recorded signing reached MLB far more often than debutants without one:

| Debut season | With recorded signing | Reached MLB | Without recorded signing | Reached MLB |
|---|---|---|---|---|
| 2011 | 353 | 9.1% | 336 | 5.4% |
| 2012 | 647 | 9.7% | 53 | 3.8% |
| 2013 | 341 | 13.8% | 403 | 1.7% |
| 2014 | 665 | 6.6% | 167 | 4.8% |
| 2015 | 544 | 9.7% | 250 | 3.2% |
| 2016 | 807 | 8.2% | 21 | 9.5% |

**Decision:** analysis starts with the 2015-16 signing period (debut class of 2016). All 10,817 signings in the window are linked to MLB player records by id.

| Signing period | Recorded signings | Debut-class capture | Coverage class | Ranked prospects listed | Ranked bonuses reported |
|---|---|---|---|---|---|
| 2010-11 | 416 | 51.2% | Partial signing coverage | 0 | 0 |
| 2011-12 | 701 | 92.4% | Partial signing coverage | 0 | 0 |
| 2012-13 | 348 | 45.8% | Partial signing coverage | 19 | 0 |
| 2013-14 | 672 | 79.9% | Partial signing coverage | 30 | 0 |
| 2014-15 | 545 | 68.5% | Partial signing coverage | 30 | 25 |
| 2015-16 | 831 | 97.5% | Relatively comprehensive within scope | 33 | 27 |
| 2016-17 | 877 | 98.8% | Relatively comprehensive within scope | 35 | 25 |
| 2017-18 | 1,167 | 99.4% | Relatively comprehensive within scope | 32 | 24 |
| 2018-19 | 1,066 | 99.0% | Relatively comprehensive within scope | 34 | 28 |
| 2019-20 | 1,019 | 99.2% | Relatively comprehensive within scope | 35 | 25 |
| 2020-21 | 843 | 99.2% | Relatively comprehensive within scope | 31 | 27 |
| 2021-22 | 984 | 98.3% | Relatively comprehensive within scope | 50 | 42 |
| 2023 | 1,035 | 98.4% | Relatively comprehensive within scope | 50 | 47 |
| 2024 | 971 | 99.7% | Relatively comprehensive within scope | 51 | 45 |
| 2025 | 1,048 | 99.2% | Relatively comprehensive within scope | 50 | 48 |
| 2026 | 976 | 98.8% | Relatively comprehensive within scope | 50 | 50 |

**Bonus disclosure.** 1,024 signings in the window (9%) have a publicly reported bonus. From 2018-19 on, MLB.com signing-day trackers list ranked prospects and all other deals of roughly $300,000 or more agreed by the article date, so a missing figure most likely means a smaller bonus but is never imputed; before 2018-19 only ranked prospects' bonuses were listed. Reported bonuses are reported figures, not audited contract values.

## 6. Player identity resolution methodology

Transaction records and Pipeline rankings both carry MLB player ids, so linkage from signing to professional record is exact. Tracker entries without an embedded player link were matched in tiers: (1) link to the player page (exact); (2) same list year and rank with a name check (high); (3) unique name within the list year, or name plus club plus signing period against the transaction log (medium); (4) manually reviewed name variants with documented evidence (`config/manual_matches.csv`). Names are compared after removing accents, punctuation and generational suffixes, tolerating dropped middle or maternal names. Matching never relies on a name alone when another candidate is close.

Results: ranked-list tracker entries medium 244, high 171, exact 50, reviewed 14, unmatched 11; $300K+ list entries high 646, unmatched 50, medium 1, ambiguous 1. Unmatched and ambiguous entries stay in the audit table and are never used. Bonuses parsed from scouting-profile text agreed with tracker figures in only 88% of 200 overlapping cases and are therefore excluded. A reported bonus is used only when the tracker's club matches the club in the transaction log (four reported deals were completed with a different club).

## 7. Outcome definitions

- **Levels.** One ladder across the 2021 restructuring: Rookie/DSL; Rookie Advanced or short-season A (before 2021); Single-A; High-A; Double-A; Triple-A; MLB. Only MLB-affiliated teams count. Single-A attainment is not comparable across eras (short-season leagues disappeared in 2021), so High-A and above are the primary milestones.
- **Follow-up.** Seasons after signing: July signings start the next season, January signings the same season. A rate "within H seasons" includes only players whose H-th season has been completed: 8,696 players for three seasons, 6,696 for five and 3,941 for seven.
- **The cancelled 2020 season.** Two conventions are reported for the same players. *Skipped* (primary): every player gets the same number of seasons with games, but players whose window spans 2020 are about a year older at its end. *Counted*: ages align, but those players have one fewer season with games. Neither is neutral; any result that changes between them is reported as a range or as inconclusive. The 2019-20 class is also unusual: 90% of its signings ever appeared in an affiliated game (the share that never played is several times that of other classes), because no minor league games were played in its first season.
- **Pathway status.** Reached MLB; active (an affiliated game in 2025 or 2026); left affiliated ball (no affiliated game since 2024 or earlier); never appeared. Recent signings are "follow-up incomplete", never failures. Excluding players who never appeared changes the five-season Double-A rate from 12.7% to 13.2%.

## 8. Historical market findings

![Market composition](figures/fig02_market_share.png)

**Composition.** The Dominican Republic (49%) and Venezuela (35%) account for 84% of 10,817 recorded signings (2015-16 to 2026). Venezuela's share rose from 31% (2015-17) to 38% (2024-26).

**Organization participation.** Each market is compared with what would happen if its signings were spread at random across 30 clubs (small markets look concentrated by chance alone):

| Birth country (200+ signings) | Signings | Clubs signing | Top-three club share | Expected at random |
|---|---|---|---|---|
| Dominican Republic | 5,340 | 30 | 15% | 11% |
| Venezuela | 3,748 | 30 | 16% | 12% |
| Mexico | 437 | 28 | 27% | 15% |
| Cuba | 309 | 30 | 22% | 16% |
| Colombia | 224 | 29 | 22% | 17% |
| Panama | 218 | 29 | 16% | 17% |

Among markets with at least 200 recorded signings, the three most active organizations account for 27% of Mexico's 437 signings, versus 15% expected if those signings were spread at random across 30 clubs (Dominican Republic 15% vs. 11%, Venezuela 16% vs. 12%). Smaller markets also look concentrated, but with too few signings to distinguish that from chance. This describes recorded acquisition activity, not scouting competition, and Mexican players bought from Mexican League clubs are not in the signing log.

**Spending and timing.** From 2018-19 to 2026, publicly reported signings of $300K or more (10%-15% of each period's signings) account for at least 50%-71% of league-wide initial bonus pools in every period. Over the same periods, 86% of ranked prospects and 92% of other $300K+ signings were completed on opening day, versus 41% of signings without a reported bonus.

![Pool share](figures/fig03_pool_share.png)

![Timing](figures/fig04_timing.png)

Transaction dates show when deals were recorded, not when players were first evaluated or when agreements were reached; the timing pattern is consistent with widely reported early agreements but cannot date them.

**Reported prices.** Among reported $300K+ signings, the median reported bonus ranged from $400K to $700K by period. Cuban signees carried the highest median reported bonus ($749K, n=54.0).

## 9. Player development findings

![Funnel](figures/fig05_funnel.png)

Share reaching each level or higher (first value: 2020 skipped; second: 2020 counted as a season):

| Level | Within 3 seasons | Within 5 seasons | Within 7 seasons |
|---|---|---|---|
| Single-A (full-season) | 24.3% / 18.4% | 37.8% / 36.0% | 36.8% / 36.8% |
| High-A | 8.0% / 5.2% | 23.6% / 19.7% | 26.7% / 26.4% |
| Double-A | 2.8% / 1.8% | 12.7% / 8.6% | 18.2% / 17.3% |
| Triple-A | 1.1% / 0.7% | 6.2% / 4.0% | 11.7% / 10.2% |
| MLB | 0.2% / 0.1% | 2.3% / 1.4% | 5.0% / 4.2% |

Different windows include different signing classes (seven seasons: 2015-16 to 2018-19 only), so rates are not comparable across columns.

Denominators: 8,696 (3 seasons), 6,696 (5) and 3,941 (7).

**Signing classes.** Skipping the cancelled 2020 season, Double-A within five seasons fell from 15%-16% (2015-16 and 2016-17 classes) to 9.9%-10.0% (2020-21 and 2021-22). Counting 2020 as one of the five, the earlier classes reached 7.3%-10.3%, close to the recent classes. Players in the earlier classes were about a year older at the end of the skipped-season window (median age 23.1 vs. 21.7). For MLB within seven seasons, the 2015-16 class reached 7.1% (2020 skipped) or 6.1% (counted), and the 2018-19 class 3.4% or 2.5%. Conclusion: no trend across the 2020 gap is established.

![Cohorts](figures/fig07_cohorts.png)

**Age and position.** Within five seasons, players signed at 19-22 reached Double-A at 16.0% versus 14.5% at 16; position players at 15.4% versus pitchers at 10.3%. In a multivariable model (associations only; reference groups: age 16, position players, Dominican Republic, no reported bonus), odds ratios were 1.32 (95% CI 1.03-1.70) for signing at 19-22, 0.76 (95% CI 0.65-0.90) for pitchers, 5.52 (95% CI 4.11-7.43) for ranked prospects and 2.25 (95% CI 1.62-3.11) for unranked signings with a reported $300K+ bonus (reported only from 2018-19, so that estimate rests on those classes).

**Markets.** Cuban-born signees reached Double-A within five seasons at 41% (n=180) versus 10.6% for Dominican-born signees (n=3,449). Cuban signees are older at signing, more often ranked, and many had professional experience in Cuba; public data cannot separate that selection from talent. Adjusted for age, position, prominence and class, the Cuban odds ratio is still 4.39 (95% CI 3.10-6.22). That is consistent with selection of older, more experienced and more scrutinized signees, but public data cannot separate selection from talent.

![Market outcomes](figures/fig08_market_outcomes.png)

**Organizations.** After beta-binomial partial pooling, 2 of 30 organizations (HOU, SD) have five-season Double-A intervals that exclude the league rate. Organization differences mix signing strategy, development and promotion policy and cannot be separated publicly; no organization ranking is presented in the application.

**Time to milestones.** Discrete-time cumulative incidence curves (leaving affiliated ball as a competing event; active players censored) use all classes in the window and agree with the fixed-window rates; they are in `data/processed/cumulative_incidence_*.csv`.

## 10. Acquisition cost findings

![Bonus tiers](figures/fig06_bonus_tiers.png)

| Reported bonus | Double-A within 5 (2018-19 to 2021-22) | n | MLB within 7 (2015-16 to 2018-19) | n |
|---|---|---|---|---|
| $300K-$499K | 15% | 174 | 7% | 60 |
| $500K-$999K | 23% | 115 | 14% | 29 |
| $1M-$1.99M | 34% | 86 | 21% | 52 |
| $2M+ | 49% | 43 | 28% | 36 |
| Not reported | 9% | 3,403 | 5% | 3,764 |

The gradient is steep and survives expressing bonuses relative to each period's average pool (Double-A rates $1M-$1.99M 39%, $2M+ 45%, $300K-$499K 16%, $500K-$999K 26%). It is an association: price reflects consensus evaluation and also buys opportunity.

**Reported bonus dollars per milestone (descriptive only).** This ratio is simply each tier's attainment rate divided by its price, it covers only players with reported bonuses, and it does not show that cheaper signings are more efficient (it ignores everyone below the reporting threshold and every non-bonus cost). Per $1M of reported bonus, $300K-$499K signings produced 0.41 Double-A players (95% CI 0.27-0.56) versus 0.17 for $2M+ (0.12-0.22): reported bonus dollars per Double-A player were $2.43M versus $5.98M. These figures ignore scouting, development, salary and opportunity costs and the value of trades, and they compare only players with reported bonuses.

**Where MLB playing time came from.** Playing time is measured inside each player's seven-season window, and definitions are held constant: ranking status is defined the same way every year, while "reported bonus" is consistent only in the 2018-19 class. Within each player's first seven seasons, ranked prospects (3.2% of the 2015-16 to 2018-19 classes) produced 30% of the classes' MLB playing time (95% interval 19%-41%). In the 2018-19 class, the only one with complete $300K+ bonus lists and seven completed seasons, the 10% of signings with a reported bonus produced 38% (12%-67%). Removing the five largest contributors from either group moves the ranked share to 19%-34%. Counting 2020 as a season, the ranked share is 35%. Ranked prospects reached MLB far more often per player (35 of 125) than other signings (163 of 3,816), so this is a statement about where public information stops, not about which players are undervalued. Within the 2018-19 class the interval is wide (36 players with MLB time), and removing that class's five largest reported-bonus contributors drops the reported share to 7%.

**Examples.** Vladimir Guerrero Jr. ($3.90M, 2015) became an MLB regular; Elly De La Cruz signed for $65K in 2018 according to MLB.com and debuted in 2023; Bayron Lora ($4.20M, 2019) has not appeared in an affiliated game since 2021; Leo De Vries ($4.20M, 2024) reached Double-A in 2025 and remains unresolved.

## 11. Statistical validation

Regularized logistic models used only signing-time information (age, position, birth-country market, Pipeline ranking, reported bonus, opening-day signing). Preprocessing and regularization strength were fit on training data only.

| Validation | Model | Test players | AUC | Brier skill vs. base rate |
|---|---|---|---|---|
| high_a_3_realtime | base | 3,736 | 0.496 | -0.1% |
| high_a_3_realtime | prominence | 3,736 | 0.676 | -2.0% |
| high_a_3_realtime | signing_time | 3,736 | 0.668 | -1.0% |
| high_a_3_realtime | signing_time_plus_market | 3,736 | 0.678 | -1.4% |
| aa_5_out_of_time | base | 4,988 | 0.538 | 0.2% |
| aa_5_out_of_time | prominence | 4,988 | 0.608 | 2.7% |
| aa_5_out_of_time | signing_time | 4,988 | 0.612 | 2.9% |
| aa_5_out_of_time | signing_time_plus_market | 4,988 | 0.648 | 4.1% |
| mlb_7_out_of_time | base | 2,233 | 0.525 | 0.0% |
| mlb_7_out_of_time | prominence | 2,233 | 0.633 | 2.7% |
| mlb_7_out_of_time | signing_time | 2,233 | 0.627 | 2.1% |
| mlb_7_out_of_time | signing_time_plus_market | 2,233 | 0.642 | 0.8% |

- **Real-time design (High-A within three seasons).** For each test class, training used only players whose outcome window had closed before that class's signing period opened. This is the primary test. The model ranked players reasonably (AUC 0.67) but its Brier skill was -1.0%: it predicted 9.9% would reach High-A when 5.6% did. The base rate itself shifted between the training and test classes, partly because training windows span the cancelled 2020 season. The meaning of "bonus reported" also changes in 2018-19, when $300K+ lists begin.
- **Out-of-time designs (Double-A within five, MLB within seven).** Forward-chained by class; long-horizon labels would not have been available in real time, so these test stability across classes. Brier skill was 2.9% and 2.1%; prominence alone (ranking and bonus) achieved 2.7% for Double-A.
- **Market increment.** Adding market changed the pooled Double-A Brier score by -0.0013 (bootstrap 95% CI -0.0028 to +0.0003), within noise.

**Admission decision.** The models are not used in the application: they add little over base rates and prominence, and their calibration depends on base rates that drift.

![Calibration](figures/fig09_calibration.png)

## 12. Scouting resource allocation formulation

Each market *m* has an assumed pool of N evaluation-worthy prospects per period, an assumed share f already covered, and an uncertainty level u (0, 0.5 or 1). Each scout-day evaluates r prospects drawn at random, so additional days find new players with diminishing returns:

U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r·x / N_m)),  v_m = 1 + β·u_m

maximize Σ U_m(x_m) subject to Σ c_m·x_m ≤ B and L_m ≤ x_m ≤ H_m, with x_m integer scout-days.

β expresses how much the decision-maker values learning about less-understood markets; c is the relative cost of a scout-day. Utility is in "information value" units (value-weighted unseen prospects that get evaluated), never WAR, dollars or probabilities; the objective does not model talent yield, price, signability or timing. The optimized plan is the exact integer optimum by dynamic programming over 0.05-day budget units, verified against exhaustive enumeration; four rule-based strategies (equal; established-market emphasis ∝ N·f; exploration emphasis ∝ N·(1−f)·(0.5+u); balanced) are scored with the same objective. Defaults: pool sizes proportional to each market's share of recorded signings (2020-21 to 2026) scaled to a total of 1,000 prospects, and uncertainty from the thinness of the public record; both derive from public signing records, which show where clubs sign players rather than where talent is. Coverage, costs, the 1,000 total, r = 4.0 and β = 1.0 are purely hypothetical.

## 13. Scenario analysis and sensitivity results

Under the default scenario (300 budget units), the optimized plan allocates Dominican Republic 70, Venezuela 120, Mexico 20, Colombia 12, Panama 13, Other Caribbean 10, Asia-Pacific 6 scout-days. Relative modeled value: Equal Allocation 71%, Established Market Emphasis 81%, Exploration Emphasis 96%, Balanced Strategy 98%, Optimized Scenario 100%.

![Planner](figures/fig10_planner.png)

**The overall pool size matters most.** The default total of 1,000 evaluation-worthy prospects per period is an assumption. Scaling every pool changes the plan:

| All pools scaled by | Total prospects | Optimized scout-days (Dominican Republic, Venezuela, Mexico, Colombia, Panama, Other Caribbean, Asia-Pacific) | Equal split, share of optimized value | Balanced rule |
|---|---|---|---|---|
| ×0.5 | 500 | 101, 109, 16, 9, 10, 7, 5 | 71% | 99% |
| ×1 | 1,000 | 70, 120, 20, 12, 13, 10, 6 | 71% | 98% |
| ×2 | 2,000 | 14, 136, 29, 18, 20, 14, 9 | 79% | 92% |
| ×4 | 4,000 | 0, 110, 39, 28, 30, 21, 12 | 89% | 82% |

With small pools relative to scouting capacity, small markets saturate after a few days and effort concentrates where large pools remain unseen; with large pools, extra days keep finding new players everywhere and effort shifts toward less-covered markets (at ×4 the Dominican Republic receives 0 scout-days).

Across 2,000 perturbed scenarios (overall pool size varied by a common factor, each pool by its uncertainty level, coverage shifted a level 30% of the time, costs ±10%, evaluation rate ±20%), the median reallocation was 13% of the budget ("stable"). The most influential single assumptions were: Dominican Republic: coverage moderate (54 scout-days move); All markets: all prospect pools twice as large (53 scout-days move); Venezuela: coverage extensive (53 scout-days move). The decision is therefore most sensitive to beliefs about pool size and existing coverage, which are exactly the quantities public data cannot measure.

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
