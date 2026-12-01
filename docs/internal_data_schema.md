# Internal data readiness: replacing planner assumptions with organizational data

The public planner runs on explicit assumptions because the key quantities are not public. An organization could estimate each one from records it already keeps. This document specifies the minimum tables and how each would replace a hypothetical input. No upload interface is provided in the public application by design.

## Tables

### `scout_days`
| Column | Type | Notes |
|---|---|---|
| `scout_id` | string | Pseudonymous id |
| `date` | date | |
| `market` | string | Country or sub-region scouted |
| `activity` | enum | showcase, academy visit, game, private workout, travel |
| `cost_usd` | number | Travel and evaluation cost attributable to the day |

### `evaluations`
| Column | Type | Notes |
|---|---|---|
| `evaluation_id` | string | |
| `player_id` | string | Internal id, linkable to MLBAM id after signing |
| `scout_id`, `date`, `market` | | |
| `overall_grade`, `tool_grades` | number / json | Grades at the time of evaluation |
| `confidence` | number | Evaluator's stated confidence |
| `is_follow_up` | bool | Repeat look at an already-seen player |

### `eligible_players`
| Column | Type | Notes |
|---|---|---|
| `player_id`, `market`, `birth_date` | | Registered or known eligible players |
| `first_seen_date` | date | First internal evaluation (null if never seen) |
| `signing_period` | string | Period of eligibility |

### `acquisition_decisions`
| Column | Type | Notes |
|---|---|---|
| `player_id`, `decision_date`, `decision` | | pursued, passed, signed, lost to another club |
| `offer_usd`, `bonus_usd` | number | Internal offer and final bonus |
| `agreement_date`, `signing_date` | date | Kept separate on purpose |

### `development`
Season-level affiliated levels and internal development grades after signing (joins on MLBAM id).

## Mapping to planner inputs

| Planner input (public version) | Internal estimate | Why it improves the framework |
|---|---|---|
| Prospect pool N (assumed, default from signing shares) | Count of eligible players per market and period in `eligible_players` | Replaces "where clubs sign" with "where eligible players are" |
| Existing coverage f (Limited/Moderate/Extensive) | Share of eligible players with at least one evaluation | Measures the quantity the default scenario is most sensitive to |
| Prospects evaluated per scout-day r | Evaluations per scout-day by market and activity | Calibrates how fast returns diminish |
| Uncertainty u and learning weight β | Variance of grade changes between first and follow-up looks; share of decisions changed by a follow-up | Turns "value of information" into an estimated quantity |
| Cost per scout-day c | `scout_days.cost_usd` by market | Real cost structure |
| (not available publicly) | Outcomes of evaluated-but-unsigned players | Enables like-for-like market comparisons and tests of evaluation quality |

## Research questions that become answerable

1. How much better than public base rates were internal grades at signing, by market and bonus tier?
2. How many evaluations does it take before grades stabilize, and does that differ by market or age?
3. In which markets did additional looks most often change a decision?
4. What share of eligible players in each market were never seen, and how did unseen players who signed elsewhere develop?
5. How early are decisions effectively made (first evaluation and internal agreement dates versus official signing dates)?
6. Which allocation of scout-days would have maximized the number of players evaluated at least twice before the period opened?
