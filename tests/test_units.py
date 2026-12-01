"""Unit tests: normalization, signing periods, tracker parsing, identity linkage, statistics."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from research.acquisition.signing_articles import _parse_amount_strict, parse_entry, parse_threshold_list
from research.analysis.stats_utils import beta_binomial_eb, discrete_cif, hhi, shrink, wilson
from research.cleaning.bio_bonus import extract_bonus
from research.cleaning.normalize import market_group, name_similarity, normalize_country, normalize_name
from research.cleaning.periods import first_playable_season, nth_playable_season, playable_seasons_between, signing_period
from research.matching.identity import link_article_reports


# ---------------- normalization ----------------
def test_normalize_name_strips_accents_suffixes_punctuation():
    assert normalize_name("Vladimir Guerrero Jr.") == "vladimir guerrero"
    assert normalize_name("Yoelqui Céspedes") == "yoelqui cespedes"
    assert normalize_name("José De León-Pérez") == "jose de leon perez"


def test_name_similarity_tolerates_dropped_names_but_not_different_surnames():
    assert name_similarity("Jose Luis Acevedo", "Jose Acevedo") == 1.0
    assert name_similarity("Wilman Diaz", "Wilman Díaz") == 1.0
    assert name_similarity("Juan Soto", "Juan Perez") < 0.75


def test_country_aliases_and_markets():
    assert normalize_country("DOM") == "Dominican Republic"
    assert normalize_country("D.R.") == "Dominican Republic"
    assert normalize_country("Ven.") == "Venezuela"
    assert normalize_country(None) is None
    assert market_group("Curacao") == "Other Caribbean"
    assert market_group("Japan") == "Asia-Pacific"
    assert market_group("USA") == "Born in U.S./Canada/P.R."
    assert market_group("Spain") == "Europe, Africa & other"


# ---------------- periods ----------------
@pytest.mark.parametrize(
    "d,label,open_year",
    [
        (date(2015, 7, 2), "2015-16", 2015),
        (date(2016, 6, 20), "2015-16", 2015),   # closed window -> period that just closed
        (date(2019, 7, 2), "2019-20", 2019),
        (date(2020, 8, 1), "2019-20", 2019),    # no period opened in 2020
        (date(2021, 1, 15), "2020-21", 2021),
        (date(2022, 1, 15), "2021-22", 2022),
        (date(2023, 1, 15), "2023", 2023),
        (date(2026, 12, 20), "2026", 2026),
    ],
)
def test_signing_period_boundaries(d, label, open_year):
    p = signing_period(d)
    assert p.label == label and p.open_year == open_year


def test_first_playable_season_and_cancelled_2020():
    assert first_playable_season(date(2015, 7, 2)) == 2016
    assert first_playable_season(date(2019, 7, 1)) == 2019     # still the 2018-19 period
    assert first_playable_season(date(2019, 7, 2)) == 2021     # 2020 season cancelled
    assert first_playable_season(date(2023, 1, 15)) == 2023
    assert first_playable_season(date(2023, 10, 1)) == 2024    # summer leagues finished
    assert nth_playable_season(2019, 2) == 2021
    assert nth_playable_season(2016, 5) == 2021
    assert playable_seasons_between(2018, 2022) == 4


# ---------------- tracker parsing ----------------
def test_parse_entry_formats_across_years():
    e = parse_entry('1\\. **<a href="https://www.mlb.com/milb/prospects/2026/international/luis-hernandez-836582">Luis Hernández</a>, SS, Venezuela, Giants:** **$4,997,500**')
    assert e["rank"] == 1 and e["amount_usd"] == 4_997_500 and e["club"] == "Giants" and e["linked_mlbam_id"] == 836582
    e = parse_entry("1\\. Leo De Vries, SS, D.R.: Padres+ ($4.2 million)")
    assert e["amount_usd"] == 4_200_000 and e["club"] == "Padres" and e["markers"] == "+"
    e = parse_entry("27\\. Franklin Rojas, C, Ven.: Blue Jays+ ($998K)")
    assert e["amount_usd"] == 998_000 and e["club"] == "Blue Jays"
    e = parse_entry("3. Misael Urbina*, OF, Venezuela -- Twins (2,750,000)")
    assert e["amount_usd"] == 2_750_000 and e["name"] == "Misael Urbina"
    e = parse_entry("1. Eddy Julio Martinez, OF, Cuba - TBA")
    assert e["amount_usd"] is None and e["club"] is None
    e = parse_entry("31\\. Carlos Silva, C, Ven.: Twins ($1,100.000)")
    assert e["amount_usd"] == 1_100_000 and e["amount_typo_corrected"]


def test_strict_amounts_reject_malformed_grouping():
    assert _parse_amount_strict("$650,000") == (650_000, False)
    assert _parse_amount_strict("$1.7 million") == (1_700_000, False)
    assert _parse_amount_strict("$300,0000") == (None, True)


def test_threshold_list_parsing():
    page = ('"content":"Here\'s a look at other prospects who signed for $300,000 or more:\\n\\nAngels\\n'
            'Carlos Castillo, OF, Dominican Republic -- $1,000,000\\nAstros\\nYohander Martinez, SS, Venezuela -- $300,000"')
    rows = parse_threshold_list(page)
    assert [(r["club"], r["name"], r["amount_usd"]) for r in rows] == [
        ("Angels", "Carlos Castillo", 1_000_000), ("Astros", "Yohander Martinez", 300_000)]


def test_bio_extraction_is_conservative():
    amt, status = extract_bonus("<p>Jimenez signed with the Cubs for $2.8 million.</p>", "Eloy", "Jimenez")
    assert amt == 2_800_000 and status == "extracted"
    amt, status = extract_bonus("<p>The club spent a total outlay of $8.22 million on its pool.</p>", "A", "B")
    assert amt is None


# ---------------- identity linkage ----------------
def test_link_article_reports_exact_rank_and_ambiguous():
    rankings = pd.DataFrame({
        "list_year": [2020] * 3, "rank": [1, 2, 3], "mlbam_id": [101, 102, 103],
        "first_name": ["Juan", "Jose", "Jose"], "last_name": ["Perez", "Ramirez", "Ramires"],
        "birth_country": ["Dominican Republic", "Venezuela", "Venezuela"],
    })
    articles = pd.DataFrame({
        "list_year": [2020, 2020, 2020], "rank": [1, 9, None], "name": ["Juan Perez", "Jose Ramirez", "Pedro Gomez"],
        "linked_mlbam_id": [None, None, None], "country_raw": ["D.R.", "Ven.", "D.R."],
    })
    out = link_article_reports(articles, rankings)
    assert out.loc[0, "mlbam_id"] == 101 and out.loc[0, "match_confidence"] == "high"
    assert out.loc[1, "match_confidence"] in {"medium", "ambiguous"}
    assert pd.isna(out.loc[2, "mlbam_id"]) and out.loc[2, "match_confidence"] == "unmatched"


# ---------------- statistics ----------------
def test_wilson_interval_known_values():
    lo, hi = wilson(10, 100)
    assert lo == pytest.approx(0.0552, abs=1e-3) and hi == pytest.approx(0.1744, abs=1e-3)
    assert wilson(0, 0) != wilson(0, 0) or np.isnan(wilson(0, 0)[0])


def test_hhi_bounds():
    assert hhi(np.ones(30)) == pytest.approx(10000 / 30)
    assert hhi(np.array([5, 0, 0])) == pytest.approx(10000)


def test_partial_pooling_shrinks_small_groups_more():
    events = np.array([2, 200, 15])
    n = np.array([10, 1000, 100])
    a, b = beta_binomial_eb(events, n)
    pooled = shrink(events, n, a, b)
    overall = events.sum() / n.sum()
    assert abs(pooled[0] - overall) < abs(events[0] / n[0] - overall)


def test_discrete_cif_matches_hand_calculation():
    # 4 players: reach in season 1; reach in season 2; exit in season 2; censored after season 2.
    ev = np.array([1, 2, np.nan, np.nan])
    ex = np.array([np.nan, np.nan, 2, np.nan])
    ce = np.array([5, 5, 5, 2])
    t = discrete_cif(ev, ex, ce, 3)
    assert t.cumulative_incidence.iloc[0] == pytest.approx(0.25)
    # Season 2: 3 at risk, 1 event, 1 exit -> CIF = 0.25 + 0.75 * 1/3 = 0.5
    assert t.cumulative_incidence.iloc[1] == pytest.approx(0.5)
