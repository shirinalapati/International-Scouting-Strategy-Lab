# Data quality and selection-bias report

Generated 2026-11-30 from `reports/numbers.json`. All counts refer to the in-scope population defined in `research/cleaning/signings.py`.

## Scope filters

| Rule | Excluded | Remaining |
|---|---|---|
| first non-major-league SFA with an affiliated club (all birthplaces) | 0 | 23,163 |
| signed on or after 2010-07-02 | 266 | 22,897 |
| biography available with birth country | 89 | 22,808 |
| born outside draft jurisdictions (or born in one and signed undrafted before 17.5) | 7,820 | 14,988 |
| never drafted | 154 | 14,834 |
| signing is the first recorded transaction | 996 | 13,838 |
| signing age 15.5-22.99 | 339 | 13,499 |

## Independent completeness check (transaction log vs. debutants)

Internationally born, undrafted players by debut season and the share with a recorded signing. Debut seasons 2016 onward correspond to the analysis window.

| Debut season | International debutants | With recorded signing | Capture rate |
|---|---|---|---|
| 2011 | 689 | 353 | 51.2% |
| 2012 | 700 | 647 | 92.4% |
| 2013 | 744 | 341 | 45.8% |
| 2014 | 832 | 665 | 79.9% |
| 2015 | 794 | 544 | 68.5% |
| 2016 | 828 | 807 | 97.5% |
| 2017 | 862 | 852 | 98.8% |
| 2018 | 1,111 | 1,104 | 99.4% |
| 2019 | 1,038 | 1,028 | 99.0% |
| 2021 | 1,506 | 1,494 | 99.2% |
| 2022 | 1,049 | 1,031 | 98.3% |
| 2023 | 995 | 979 | 98.4% |
| 2024 | 997 | 994 | 99.7% |
| 2025 | 1,011 | 1,003 | 99.2% |
| 2026 | 1,092 | 1,079 | 98.8% |

Selection in early years: debutants with a recorded signing reached MLB two to nine times as often as those without (see the research report, Section 5). Conclusion: 2010-11 to 2014-15 records are partial and skewed toward eventual major leaguers and are excluded from analysis.

## Cohort-by-source coverage (analysis window and earlier periods)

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

## Disclosure and linkage by period (all in-scope signings)

| Period | Signings | Ranked | Bonus reported | Reported share | Appeared in affiliated games |
|---|---|---|---|---|---|
| 2010-11 | 416 | 0 | 0 | 0.0% | 398 |
| 2011-12 | 701 | 0 | 0 | 0.0% | 675 |
| 2012-13 | 348 | 14 | 0 | 0.0% | 335 |
| 2013-14 | 672 | 27 | 0 | 0.0% | 653 |
| 2014-15 | 545 | 26 | 23 | 4.2% | 537 |
| 2015-16 | 831 | 29 | 26 | 3.1% | 809 |
| 2016-17 | 877 | 33 | 24 | 2.7% | 856 |
| 2017-18 | 1,167 | 31 | 24 | 2.1% | 1,124 |
| 2018-19 | 1,066 | 32 | 103 | 9.7% | 1,033 |
| 2019-20 | 1,019 | 28 | 97 | 9.5% | 913 |
| 2020-21 | 843 | 29 | 104 | 12.3% | 817 |
| 2021-22 | 984 | 49 | 114 | 11.6% | 971 |
| 2023 | 1,035 | 50 | 109 | 10.5% | 1,017 |
| 2024 | 971 | 46 | 126 | 13.0% | 945 |
| 2025 | 1,048 | 49 | 147 | 14.0% | 1,016 |
| 2026 | 976 | 50 | 150 | 15.4% | 838 |

Every in-scope signing is linked to an MLB player record by id (linkage rate 100% by construction); outcome data availability is reflected in "appeared".

## Is the bonus-disclosed subset representative? (periods with $300K+ lists)

| Group | n | Median age | Pitchers | Dominican Rep. | Venezuela | Cuba | Signed opening day |
|---|---|---|---|---|---|---|---|
| All recorded signings | 7,942 | 17.3 | 54% | 48% | 36% | 3.1% | 47% |
| Bonus reported | 950 | 17.0 | 12% | 53% | 34% | 5.7% | 91% |
| Bonus not reported | 6,992 | 17.4 | 60% | 47% | 36% | 2.7% | 41% |

The reported subset is younger at signing, more often position players, more often Cuban and overwhelmingly signed on opening day. Findings based on reported bonuses describe that population, not all signings.

## Ranked-prospect lists

| List year | Prospects (incl. tracker-only) | On archived list | Bonus used in analysis | In signing scope |
|---|---|---|---|---|
| 2012 | 19 | 19 | 0 | 15 |
| 2013 | 30 | 30 | 0 | 27 |
| 2014 | 30 | 30 | 25 | 27 |
| 2015 | 33 | 30 | 27 | 32 |
| 2016 | 35 | 30 | 25 | 33 |
| 2017 | 32 | 30 | 24 | 31 |
| 2018 | 34 | 30 | 28 | 33 |
| 2019 | 35 | 30 | 25 | 34 |
| 2021 | 31 | 30 | 27 | 30 |
| 2022 | 50 | 50 | 42 | 49 |
| 2023 | 50 | 50 | 47 | 50 |
| 2024 | 51 | 50 | 45 | 47 |
| 2025 | 50 | 50 | 48 | 49 |
| 2026 | 50 | 50 | 50 | 50 |

## Matching quality

- Ranked-list tracker entries: medium 244, high 171, exact 50, reviewed 14, unmatched 11.
- $300K+ list entries: high 646, unmatched 50, medium 1, ambiguous 1.
- Profile-text bonus extraction agreed with trackers in 88% of 200 overlapping cases; not used.
- Three tracker amounts with malformed digit grouping (e.g. "$300,0000") were excluded rather than guessed; one ("$1,100.000") was corrected to $1,100,000 with the original text retained.

## Automated validation

`tests/test_data_quality.py` checks: one record per player and transaction; no zero or missing-as-zero bonuses; valid signing ages and dates; milestone chronology; recent cohorts never counted as failures; denominators equal eligibility counts; monotone milestone funnels; organization and market assignment; no outcome variables among model features; findings text matches computed numbers; app data matches the research outputs; and spot checks of independently verifiable players (a high-profile signing and lesser-known players).

## Remaining limitations

Birth country is a proxy for signing market; the transaction log omits Mexican League purchases; reported bonuses are reported, not audited; and later-period deals are under-represented in bonus lists.
