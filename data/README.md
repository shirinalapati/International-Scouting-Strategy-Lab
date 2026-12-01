# Data: provenance, usage and dictionary

## What is (and is not) in this repository

| Location | Contents | Committed? |
|---|---|---|
| `data/raw/` | Cached HTTP responses from the MLB Stats API and MLB.com (gzip JSON, keyed by URL with retrieval time) | No — rebuilt by the acquisition scripts |
| `data/interim/` | Parsed tables (transactions, biographies, statistics, rankings, tracker entries) | No |
| `data/processed/signings_analytic.parquet` | One row per in-scope signing with outcomes (includes birth dates) | No |
| `data/processed/*.csv` | Aggregate research outputs used by the reports | Yes |
| `data/sample/signings_sample.csv` | 40 example rows of the analytical schema (no birth dates) | Yes |
| `config/bonus_pools.csv` | Initial international bonus pools by club and period, with source URLs | Yes |
| `config/manual_matches.csv` | Reviewed name-variant links with evidence | Yes |
| `app/public/data/*.json` | Aggregates and a minimal per-signing table used by the web application | Yes |

**Usage terms.** MLB Stats API and MLB.com content is proprietary to MLB Advanced Media, L.P., which permits individual, non-commercial, non-bulk use. This project uses it for individual, non-commercial research, caches every request so nothing is downloaded twice, and does not redistribute raw responses. The application ships only derived fields needed for its views (no birth dates). Baseball-Reference data was not used (Sports Reference's terms prohibit building tools from its data without permission). Paywalled sources were not accessed.

To rebuild everything: `python scripts/run_pipeline.py` (see the root README).

## Provenance

| Field group | Source | Retrieved |
|---|---|---|
| Signing date, club, player id, position at signing | MLB Stats API `/api/v1/transactions` (typeCode `SFA`) | November 30, 2026 (cached; months within the last 60 days refreshed weekly) |
| Birth date, birth country, primary position, draft year, MLB debut | MLB Stats API `/api/v1/people` | November 30, 2026 |
| Minor league and MLB seasons by level | MLB Stats API `/api/v1/people?hydrate=stats(...)` | November 30, 2026 |
| Affiliate → MLB organization | MLB Stats API `/api/v1/teams?season=` | November 30, 2026 |
| Debut-season population (coverage audit) | MLB Stats API `/api/v1/sports/{id}/players?season=` | November 30, 2026 |
| Pipeline rank | MLB.com international prospect list pages (embedded state) | November 30, 2026 |
| Reported bonus | MLB.com signing-day trackers (URLs in `research/acquisition/signing_articles.py`) | November 30, 2026 |

Each record keeps its source URL and retrieval timestamp in the interim tables.

## Analytical dataset dictionary (`signings_analytic.parquet`)

| Field | Meaning |
|---|---|
| `mlbam_id` | MLB Advanced Media person id (identity key) |
| `player_name`, `source_name` | Current MLB name; name as written on the transaction record |
| `first_name`, `last_name`, `use_name`, `use_last_name`, `middle_name`, `name_matrilineal`, `name_suffix` | Name parts from the MLB biography (originals retained) |
| `birth_country_raw`, `birth_country` | Birth country as provided and normalized (e.g. `DOM` → Dominican Republic) |
| `born_in_draft_jurisdiction` | Born in the U.S., Puerto Rico, Canada or a U.S. territory (included only if signed undrafted before 17.5) |
| `market` | Analysis market derived from birth country (birth country is a proxy for signing market, not the same thing) |
| `birth_date`, `signing_age` | Birth date; age in years on the signing date |
| `position_at_signing`, `position_group` | Position on the transaction record; pitcher / position player |
| `signing_date` | Date the signing was recorded in the transaction log (not an agreement or evaluation date) |
| `period_open_year`, `period_label`, `period_era`, `days_from_period_open` | Signing period (see `research/cleaning/periods.py`) and timing within it |
| `first_playable_season` | First affiliated season the player could play in (2020 skipped) |
| `signing_club_id`, `signing_club_name`, `signing_org_id`, `signing_org` | Club on the record and its MLB organization in that season |
| `transaction_id`, `transaction_description` | Source transaction |
| `n_sfa_records`, `n_pre_signing_showcase_records` | Free-agent records for the player; pre-signing showcase-league records (ignored for scope) |
| `ranked_at_signing`, `pipeline_rank`, `pipeline_list_size` | On MLB Pipeline's list for the player's own signing period |
| `reported_bonus_usd` | Reported bonus (USD, nominal); missing when not publicly reported — never zero |
| `bonus_disclosure_status`, `bonus_source_url`, `bonus_club_consistent` | Disclosure category, source and whether the tracker club matches the transaction club |
| `threshold_list_period`, `on_threshold_list` | Period has a "$300,000 or more" list; player appears on it |
| `first_affiliated_season`, `last_affiliated_season`, `n_affiliated_seasons` | Affiliated career span (MLB-affiliated teams only) |
| `highest_level`, `highest_level_name` | 0 none, 1 Rookie/DSL, 2 Rookie Adv./short-season A, 3 Single-A, 4 High-A, 5 Double-A, 6 Triple-A, 7 MLB |
| `first_season_{full_season,high_a,aa,aaa,mlb}` | First season at that level or higher |
| `mlb_debut_date`, `mlb_debut_season`, `mlb_games`, `mlb_plate_appearances`, `mlb_batters_faced`, `mlb_playing_time` | MLB record; playing time = PA + batters faced |
| `pathway_status` | Reached MLB / Active (game in 2025-26) / Left affiliated ball / Never appeared |
| `followup_seasons` | Playable seasons observed through 2026 |
| `eligible_{3,5,7}`, `horizon_{3,5,7}_season` | Whether the H-season window is complete; calendar season that closes it |
| `reached_{milestone}_by_{h}` | 1/0 if eligible, missing if the window is incomplete |
| `k_aa`, `k_mlb`, `k_exit`, `k_censor` | Event-time representation for cumulative incidence |
| `prior_affiliated_stats`, `analysis_eligible`, `comprehensive_period` | Integrity flags and analysis-window flag |
| `age_group`, `bonus_tier`, `acquisition_group`, `opening_day` | Derived grouping variables |

## Coverage classes

- **Relatively comprehensive within scope:** signing periods whose matching debut class, and every later debut class, has at least 85% of internationally born, undrafted debutants with a recorded signing (2015-16 onward; 98-99% from the 2016 debut class). The 2011-12 class cleared 85% on its own but later classes fell back, so it is classed as partial.
- **Partial signing coverage:** 2010-11 to 2014-15 (excluded from analysis; records skew toward eventual major leaguers).
- **Ranked-prospect coverage / bonus-disclosed subset:** reported bonuses exist for ranked prospects (2014-2026) and other reported $300K+ signings (2018-19 onward), roughly 10-15% of signings in recent periods.
