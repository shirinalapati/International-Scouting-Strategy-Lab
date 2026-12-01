# International Scouting Strategy Lab

**Understanding international talent markets, player development, and scouting resource allocation.**

**Live application:** https://shirinalapati.github.io/International-Scouting-Strategy-Lab/
**Research report:** [reports/research_report.md](reports/research_report.md) · [PDF](reports/research_report.pdf)

## The baseball problem

Every MLB organization signs dozens of international amateurs each year, most of them 16 or 17 years old, in a market where bonuses are mostly undisclosed, evaluations happen years before players are eligible, and outcomes take five to ten years to observe. Clubs still have to decide where to send a limited number of scouts. This project asks:

**Can publicly available international signing information and subsequent player development outcomes inform international market research and the strategic allocation of scouting resources?**

1. What can we learn from historical international player acquisitions?
2. Where do historical acquisition costs and developmental outcomes suggest opportunities for further investigation?
3. How could a baseball organization strategically allocate limited scouting resources under uncertainty?

The contribution is a defensible public dataset of 10,817 international amateur signings (2015-16 to 2026) audited for completeness and selection bias, outcome comparisons over fixed follow-up windows (reported both ways around the cancelled 2020 season), and a transparent scouting-allocation planner that separates public evidence from explicit assumptions.

## Key findings

| Finding | Evidence | Confidence |
|---|---|---|
| Two countries supply most recorded signings | The Dominican Republic (49%) and Venezuela (35%) account for 84% of 10,817 recorded signings (2015-16 to 2026). Venezuela's share rose from 31% (2015-17) to 38% (2024-26). | Strongly supported |
| Most pool money goes to a small group of opening-day deals | From 2018-19 to 2026, publicly reported signings of $300K or more (10%-15% of each period's signings) account for at least 50%-71% of league-wide initial bonus pools in every period. Over the same periods, 86% of ranked prospects and 92% of other $300K+ signings were completed on opening day, versus 41% of signings without a reported bonus. | Strongly supported (lower bound) |
| Most signees never reach the upper minors | Of 3,941 players signed from 2015-16 to 2018-19, 18.2% reached Double-A and 5.0% reached MLB within seven playable seasons. Counting the cancelled 2020 season as one of the seven gives 17.3% and 4.2%. | Strongly supported (a range, because of 2020) |
| Higher reported bonuses go with much higher development rates | Double-A within five seasons rises from 15% for $300K-$499K bonuses (n=174) to 49% for $2M+ (n=43), versus 9.4% for signings without a reported bonus (n=3,403; 2018-19 to 2021-22 classes). Counting 2020 as a season, the same groups are 10%, 42% and 7.3%. | Strongly supported (association) |
| Public prominence marks a high-yield minority, not most future major leaguers | Ranked prospects (3.2% of 2015-16 to 2018-19 signings) produced 30% of those classes' MLB playing time within seven seasons (95% interval 19%-41%). | Suggestive |
| Whether recent classes develop more slowly depends on how 2020 is counted | Skipping the cancelled 2020 season, Double-A within five seasons fell from 15%-16% (2015-16 and 2016-17 classes) to 9.9%-10.0% (2020-21 and 2021-22). Counting 2020 as one of the five, the earlier classes reached 7.3%-10.3%, close to the recent classes. Players in the earlier classes were about a year older at the end of the skipped-season window (median age 23.1 vs. 21.7). | Inconclusive |
| Public information does not forecast individuals | Real-time test: AUC 0.67, Brier skill -1.0% vs. a base rate; out-of-time skill at most 2.9% | Strongly supported (no predictive model shipped) |
| Planner (hypothetical default scenario) | With 300 budget units (251 scout-days after market costs), the optimized plan gives 120 scout-days to Venezuela; equal split reaches 71% of modeled value; the plan changes substantially if the assumed total pool size changes | Hypothetical scenario result |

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

- **Population.** First free-agent contracts with an MLB organization for undrafted international amateurs aged 15.5-22 (players born in draft jurisdictions included only if signed before 17.5); Mexican League clubs' own signings and established professionals excluded. 13,499 signings since July 2010 meet the scope rules.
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
