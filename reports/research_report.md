# International Scouting Strategy Lab: Historical Acquisition Evidence and Decision-Making Under Uncertainty

*Independent research using public data. Data through 2026-11-30; development outcomes through the 2026 season.*
*Live application: https://shirinalapati.github.io/International-Scouting-Strategy-Lab/ · Code and reproducible pipeline: https://github.com/shirinalapati/International-Scouting-Strategy-Lab*

## 1. Executive summary

This project asks whether public international signing records and later development outcomes can inform international market research and the allocation of scouting effort. It assembles 10,817 international amateur signings by MLB organizations from the 2015-16 signing period through November 2026 (the window in which public transaction records are demonstrably complete), links each to its professional record, and measures development over fixed follow-up windows.

What the public record supports:

- **Where clubs sign players.** The Dominican Republic (49%) and Venezuela (35%) account for 84% of recorded signings; Venezuela's share rose from 31% (2015-17) to 38% (2024-26).
- **How concentrated spending is.** Publicly reported signings of about $300,000 or more, roughly a tenth of each class, account for at least 50%-71% of league-wide initial bonus pools in every period from 2018-19 to 2026, and 92% of those deals (and 82% of ranked prospects') were completed on opening day, versus 36% of other signings.
- **Base rates.** Of 3,941 players signed 2015-16 to 2018-19, 18.2% reached Double-A and 5.0% reached MLB within seven playable seasons.
- **Price and development move together, steeply.** Double-A within five seasons rises from 15% for reported $300K-$499K bonuses to 49% for $2M+ versus 9.4% for signings with no reported bonus (2018-19 to 2021-22 classes).
- **But most big-league playing time came from the unreported majority.** Players without a reported bonus were 95% of the 2015-16 to 2018-19 classes and produced 71% of the classes' MLB playing time; reported-bonus players were 4% of signings and produced 23%.
- **Public information does not forecast individuals well.** Signing-time models ranked players better than chance (AUC about 0.61) but improved on a base rate by only 2.9%, and development rates shifted downward for recent classes. No predictive player model is used in the application.

What it does not support: claims that any market is undervalued, that a club's scouting was effective or ineffective, or that a particular country holds untapped talent. Public data contains no scouting hours, evaluated-but-unsigned players, internal grades or complete bonus records. The project therefore pairs the descriptive evidence with a transparent scouting-allocation planner whose every input is an explicit, user-defined assumption.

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
| 2011-12 | 701 | 92.4% | Relatively comprehensive within scope | 0 | 0 |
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
- **Follow-up.** Playable seasons after signing: July signings start the next season, January signings the same season, and the cancelled 2020 minor league season is skipped. A rate "within H seasons" includes only players whose H-th season has been completed: 8,696 players for three seasons, 6,696 for five and 3,941 for seven.
- **Pathway status.** Reached MLB; active (an affiliated game in 2025 or 2026); left affiliated ball (no affiliated game since 2024 or earlier); never appeared. Recent signings are "follow-up incomplete", never failures. Excluding players who never appeared changes the five-season Double-A rate from 12.7% to 13.2%.

## 8. Historical market findings

![Market composition](figures/fig02_market_share.png)

**Composition.** The Dominican Republic (49%) and Venezuela (35%) account for 84% of 10,817 recorded signings (2015-16 to 2026). Venezuela's share rose from 31% (2015-17) to 38% (2024-26).

**Organization participation.** All 30 clubs sign players in the Dominican Republic and Venezuela, where concentration is close to what random assignment would produce (concentration index 356 and 365 versus benchmarks near 335). Mexico is the clearest exception: the three most active clubs account for 27% of recorded Mexican signings (index 531 versus 355). This describes recorded acquisition activity, not scouting competition, and Mexican players bought from Mexican League clubs are not in the signing log.

**Spending and timing.** Publicly reported signings of $300K or more (10%-15% of each period's signings) account for at least 50%-71% of league-wide initial bonus pools in every period from 2018-19 to 2026. 82% of ranked prospects and 92% of other $300K+ signings were completed on the period's opening day, versus 36% of signings without a reported bonus.

![Pool share](figures/fig03_pool_share.png)

![Timing](figures/fig04_timing.png)

Transaction dates show when deals were recorded, not when players were first evaluated or when agreements were reached; the timing pattern is consistent with widely reported early agreements but cannot date them.

**Reported prices.** Among reported $300K+ signings, the median reported bonus ranged from $400K to $700K by period. Cuban signees carried the highest median reported bonus ($749K, n=54.0).

## 9. Player development findings

![Funnel](figures/fig05_funnel.png)

| Milestone | Within 3 seasons | Within 5 seasons | Within 7 seasons |
|---|---|---|---|
| Single-A (full-season) | 24.3% | 37.8% | 36.8% |
| High-A | 8.0% | 23.6% | 26.7% |
| Double-A | 2.8% | 12.7% | 18.2% |
| Triple-A | 1.1% | 6.2% | 11.7% |
| MLB | 0.2% | 2.3% | 5.0% |

Denominators: 8,696 (3 seasons), 6,696 (5) and 3,941 (7).

**Signing classes.** Double-A within five seasons fell from 15%-16% for the 2015-16 and 2016-17 classes to 9.9%-10.0% for the 2020-21 and 2021-22 classes, using the same five-season window. MLB within seven seasons fell from 7.1% (2015-16) to 3.4% (2018-19).

![Cohorts](figures/fig07_cohorts.png)

**Age and position.** Within five seasons, players signed at 19-22 reached Double-A at 16.0% versus 14.5% at 16; position players at 15.4% versus pitchers at 10.3%. In a multivariable model (associations only), odds ratios versus 16-year-olds were 1.31 (95% CI 1.03-1.68) for 19-22, 0.76 (95% CI 0.65-0.90) for pitchers and 3.57 (95% CI 2.83-4.49) for ranked prospects.

**Markets.** Cuban-born signees reached Double-A within five seasons at 41% (n=180) versus 10.6% for Dominican-born signees (n=3,449). Cuban signees are older at signing and more often ranked; many had professional experience in Cuba. Adjusted for age, position, prominence and class, the Cuban odds ratio is still 4.58 (95% CI 3.25-6.46); this reflects selection (older, more experienced and more scrutinized signees), not inherent talent.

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

**Bonus efficiency (bonus dollars only, not ROI).** Per $1M of reported bonus, $300K-$499K signings produced 0.41 Double-A players (95% CI 0.27-0.56) versus 0.17 for $2M+ (0.12-0.22): reported bonus dollars per Double-A player were $2.43M versus $5.98M. These figures ignore scouting, development, salary and opportunity costs and the value of trades, and they compare only players with reported bonuses.

**Where MLB playing time came from.** For players signed 2015-16 to 2018-19, signings with a reported bonus were 4% of signings and produced 23% of the group's MLB playing time. Players without a reported bonus (95% of signings) produced 71%, including 43% from non-Cuban players signed in the first 30 days of a period. Ranked prospects without a reported figure (n=23) produced 6%. The top 22 MLB players (10%) produced 41% of the cohorts' MLB playing time; removing the five largest contributors from the no-reported-bonus group still leaves it with 74%. "No reported bonus" is not the same as a small bonus: some Cuban and later-period signings received large unreported bonuses.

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

- **Real-time design (High-A within three seasons).** For each test class, training used only players whose outcome window had closed before that class's signing period opened. The model ranked players reasonably (AUC 0.67) but predicted 9.9% would reach High-A when 5.6% did; the base rate itself shifted, so even the base-rate model's Brier skill is -0.1%.
- **Out-of-time designs (Double-A within five, MLB within seven).** Forward-chained by class; long-horizon labels would not have been available in real time, so these test stability across classes. Brier skill was 2.9% and 2.1%; prominence alone (ranking and bonus) achieved 2.7% for Double-A.
- **Market increment.** Adding market changed the pooled Double-A Brier score by -0.0013 (bootstrap 95% CI -0.0028 to +0.0003), within noise.

**Admission decision.** The models are not used in the application: they add little over base rates and prominence, and their calibration depends on base rates that drift.

![Calibration](figures/fig09_calibration.png)

## 12. Scouting resource allocation formulation

Each market *m* has an assumed pool of N evaluation-worthy prospects per period, an assumed share f already covered, and an uncertainty level u (0, 0.5 or 1). Each scout-day evaluates r prospects drawn at random, so additional days find new players with diminishing returns:

U_m(x) = v_m · N_m · (1 − f_m) · (1 − exp(−r·x / N_m)),  v_m = 1 + β·u_m

maximize Σ U_m(x_m) subject to Σ c_m·x_m ≤ B and L_m ≤ x_m ≤ H_m, with x_m integer scout-days.

β expresses how much the decision-maker values learning about less-understood markets; c is the relative cost of a scout-day. Utility is in "information value" units (value-weighted newly seen prospects), never WAR, dollars or probabilities. The optimized plan is the exact integer optimum by dynamic programming over 0.05-day budget units, verified against exhaustive enumeration; four rule-based strategies (equal; established-market emphasis ∝ N·f; exploration emphasis ∝ N·(1−f)·(0.5+u); balanced) are scored with the same objective. Defaults are hypothetical and documented: pool sizes proportional to each market's share of recorded signings (2020-21 to 2026) scaled to 1,000 prospects; uncertainty from the thinness of the public record; coverage, costs, r = 4.0 and β = 1.0 purely hypothetical.

## 13. Scenario analysis and sensitivity results

Under the default scenario (300 budget units), the optimized plan allocates Dominican Republic 70, Venezuela 120, Mexico 20, Colombia 12, Panama 13, Other Caribbean 10, Asia-Pacific 6 scout-days. Relative modeled value: Equal Allocation 71%, Established Market Emphasis 81%, Exploration Emphasis 96%, Balanced Strategy 98%, Optimized Scenario 100%.

![Planner](figures/fig10_planner.png)

Across 2,000 perturbed scenarios (pool sizes varied by uncertainty level, coverage shifted a level 30% of the time, costs ±10%, evaluation rate ±20%), the median reallocation was 10% of the budget ("stable"). The most influential single assumptions were: Dominican Republic coverage moderate (54 scout-days move); Venezuela coverage extensive (53 scout-days move); Venezuela coverage limited (29 scout-days move). The decision is therefore most sensitive to what an organization believes about its existing coverage in its largest markets, precisely the quantity public data cannot measure.

## 14. Practical scouting implications

1. **Use public base rates as a floor, not a forecast.** About one in five signees reaches Double-A within seven seasons; recent classes are tracking lower.
2. **Treat public price as a strong but partial signal.** The top of the market is well identified publicly (and decided by opening day); the large unreported tier is where most eventual MLB playing time originated and where private scouting has the most room to add value.
3. **Do not read country rates as talent maps.** Market differences mostly reflect who gets signed.
4. **Make allocation assumptions explicit.** The planner shows that the answer hinges on coverage and pool-size beliefs; measuring those internally is worth more than refining public-data models.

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
