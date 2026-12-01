# Validation report

Generated 2026-11-30.

## Predictive models (Module D)

Fold-level results (base rate vs. signing-time model). Real-time folds train only on outcomes that were observable when the test class's signing period opened.

| Validation | Test period | Training periods | Model | n | AUC | Brier skill | Mean predicted | Observed |
|---|---|---|---|---|---|---|---|---|
| high_a_3_realtime | 2021 | 2015,2016 | base | 843 | 0.500 | 0.0% | 8.1% | 6.3% |
| high_a_3_realtime | 2021 | 2015,2016 | signing_time | 843 | 0.687 | 2.8% | 8.4% | 6.3% |
| high_a_3_realtime | 2022 | 2015,2016,2017 | base | 984 | 0.500 | 0.0% | 9.3% | 5.0% |
| high_a_3_realtime | 2022 | 2015,2016,2017 | signing_time | 984 | 0.783 | -2.8% | 12.4% | 5.0% |
| high_a_3_realtime | 2023 | 2015,2016,2017,2018 | base | 1,035 | 0.500 | 0.0% | 9.6% | 5.9% |
| high_a_3_realtime | 2023 | 2015,2016,2017,2018 | signing_time | 1,035 | 0.672 | -6.9% | 11.9% | 5.9% |
| high_a_3_realtime | 2024 | 2015,2016,2017,2018,2019,2021 | base | 874 | 0.500 | 0.0% | 9.3% | 5.1% |
| high_a_3_realtime | 2024 | 2015,2016,2017,2018,2019,2021 | signing_time | 874 | 0.652 | 5.1% | 6.3% | 5.1% |
| aa_5_out_of_time | 2017 | 2015,2016 | base | 1,167 | 0.500 | 0.0% | 15.6% | 14.0% |
| aa_5_out_of_time | 2017 | 2015,2016 | signing_time | 1,167 | 0.622 | 4.4% | 14.9% | 14.0% |
| aa_5_out_of_time | 2018 | 2015,2016,2017 | base | 1,066 | 0.500 | 0.0% | 14.9% | 11.6% |
| aa_5_out_of_time | 2018 | 2015,2016,2017 | signing_time | 1,066 | 0.577 | 3.2% | 14.0% | 11.6% |
| aa_5_out_of_time | 2019 | 2015,2016,2017,2018 | base | 1,019 | 0.500 | 0.0% | 14.0% | 12.5% |
| aa_5_out_of_time | 2019 | 2015,2016,2017,2018 | signing_time | 1,019 | 0.623 | 2.9% | 14.5% | 12.5% |
| aa_5_out_of_time | 2021 | 2015,2016,2017,2018,2019 | base | 843 | 0.500 | 0.0% | 13.7% | 10.0% |
| aa_5_out_of_time | 2021 | 2015,2016,2017,2018,2019 | signing_time | 843 | 0.625 | -3.7% | 18.2% | 10.0% |
| aa_5_out_of_time | 2022 | 2015,2016,2017,2018,2019,2021 | base | 893 | 0.500 | 0.0% | 13.2% | 9.9% |
| aa_5_out_of_time | 2022 | 2015,2016,2017,2018,2019,2021 | signing_time | 893 | 0.656 | 5.1% | 10.3% | 9.9% |
| mlb_7_out_of_time | 2017 | 2015,2016 | base | 1,167 | 0.500 | 0.0% | 6.7% | 4.1% |
| mlb_7_out_of_time | 2017 | 2015,2016 | signing_time | 1,167 | 0.621 | 2.6% | 6.4% | 4.1% |
| mlb_7_out_of_time | 2018 | 2015,2016,2017 | base | 1,066 | 0.500 | 0.0% | 5.7% | 3.4% |
| mlb_7_out_of_time | 2018 | 2015,2016,2017 | signing_time | 1,066 | 0.609 | 1.4% | 5.2% | 3.4% |

Market increment (Brier difference with minus without market; negative favors market): high_a_3_realtime: +0.0002 (95% CI -0.0014 to +0.0018), aa_5_out_of_time: -0.0013 (95% CI -0.0028 to +0.0003), mlb_7_out_of_time: +0.0005 (95% CI -0.0001 to +0.0011).

Calibration (Double-A within five seasons, out-of-time):

| Mean predicted | Observed | n |
|---|---|---|
| 0.072 | 0.082 | 624 |
| 0.099 | 0.063 | 623 |
| 0.113 | 0.099 | 624 |
| 0.122 | 0.090 | 623 |
| 0.133 | 0.133 | 623 |
| 0.150 | 0.115 | 624 |
| 0.170 | 0.146 | 623 |
| 0.290 | 0.212 | 624 |

Decision: models are not admitted to the application (small skill gains; base-rate drift).

## Optimization (Module E)

- `tests/test_optimizer.py` (Python): exact solver equals exhaustive enumeration on 150 random small problems; fast solver within 2% (mean under 0.2%) of the exact optimum on realistic problems; budgets never exceeded; bounds and non-negativity respected; infeasible minimums reported; identical markets treated identically; modeled value never decreases with budget; the optimized plan weakly dominates every rule-based strategy under the shared objective; Monte Carlo reproducible with a seed; extreme inputs handled.
- `app/src/lib/optimizer.test.ts` (TypeScript): the browser implementation reproduces the Python reference on 26 exported cases (exact optimum values, fast-solver allocations and every rule-based strategy), plus the same invariants.

## Frontend

`app/e2e/app.spec.ts` (Playwright, desktop and mobile): primary navigation, direct navigation and refresh on every route, filters, chart view toggles, tooltips on keyboard focus, table views, empty states, player search/sort/filter/pagination, recent signings never labeled failures, planner budget/strategy/assumption changes, reset, infeasible scenarios, repository and report links, no horizontal overflow and no console errors.
