"""Data-quality and statistical-integrity tests on the built analytical dataset.

These run after `python scripts/run_pipeline.py`. They are skipped on a fresh clone without
data (the underlying source data is not redistributed in this repository).
"""

import json

import numpy as np
import pandas as pd
import pytest

from research.common.config import APP_DATA, PROCESSED, REPORTS
from research.common.teams import ORGS
from research.cleaning.normalize import market_group
from research.modeling import validate

DATA = PROCESSED / "signings_analytic.parquet"
pytestmark = pytest.mark.skipif(not DATA.exists(), reason="run scripts/run_pipeline.py first")


@pytest.fixture(scope="module")
def df():
    return pd.read_parquet(DATA)


@pytest.fixture(scope="module")
def a(df):
    return df[df.analysis_eligible]


@pytest.fixture(scope="module")
def numbers():
    return json.loads((REPORTS / "numbers.json").read_text())


def test_one_record_per_player(df):
    assert df.mlbam_id.is_unique
    assert df.transaction_id.is_unique


def test_missing_bonuses_are_never_zero(df):
    b = df.reported_bonus_usd
    assert (b.dropna() > 0).all(), "reported bonuses must be positive"
    assert (b.dropna() >= 250_000).all(), "public sources report bonuses only at/above roughly $300K"
    assert b.isna().sum() > 0.8 * len(df), "most bonuses are undisclosed and must stay missing"
    assert (df.loc[b.isna(), "bonus_disclosure_status"] != "Reported (MLB.com signing tracker)").all()


def test_signing_ages_and_dates_valid(df):
    assert df.signing_age.between(15.5, 23).all()
    d = pd.to_datetime(df.signing_date)
    assert d.min() >= pd.Timestamp("2010-07-02") and d.max() <= pd.Timestamp("2026-12-15")
    assert (df.days_from_period_open >= 0).all() and (df.days_from_period_open <= 560).all()


def test_development_chronology(a):
    order = ["first_season_full_season", "first_season_high_a", "first_season_aa", "first_season_aaa", "first_season_mlb"]
    for lo, hi in zip(order, order[1:]):
        both = a[[lo, hi]].dropna()
        assert (both[lo] <= both[hi]).all(), f"{lo} after {hi}"
    started = a.dropna(subset=["first_affiliated_season"])
    assert (started.first_affiliated_season >= pd.to_datetime(started.signing_date).dt.year).all()


def test_recent_cohorts_never_counted_as_failures(df):
    for h in (3, 5, 7):
        not_eligible = df[df[f"eligible_{h}"] != True]  # noqa: E712
        for ms in ("full_season", "high_a", "aa", "aaa", "mlb"):
            assert not_eligible[f"reached_{ms}_by_{h}"].isna().all(), f"{ms} by {h} filled for ineligible players"
    assert df[df.period_open_year >= 2019].eligible_7.ne(True).all()
    assert df[df.period_open_year >= 2023].eligible_5.ne(True).all()


def test_denominators_match_eligibility(a, numbers):
    for h in ("3", "5", "7"):
        assert numbers["eligible"][h] == int((a[f"eligible_{h}"] == True).sum())  # noqa: E712
        f = {r["milestone"]: r for r in numbers["funnels"][h]}
        assert all(r["n"] == numbers["eligible"][h] for r in f.values())


def test_funnel_is_monotone(numbers):
    for h, rows in numbers["funnels"].items():
        rates = [r["rate"] for r in rows]  # ordered Single-A ... MLB
        assert all(x >= y for x, y in zip(rates, rates[1:])), h


def test_organizations_and_markets_assigned(df):
    assert df.signing_org_id.isin(list(ORGS)).all()
    assert (df.market == df.birth_country.map(market_group)).all()


def test_no_outcome_leakage_in_model_features():
    features = set(validate.NUMERIC + validate.CATEGORICAL_BASE + validate.MARKET)
    banned = ("reached", "first_season", "highest", "mlb_", "pathway", "last_affiliated", "k_")
    assert not any(f.startswith(b) for f in features for b in banned)


def test_findings_quote_computed_numbers(numbers):
    f = {x["id"]: x for x in numbers["findings"]}
    f7 = {r["milestone"]: r for r in numbers["funnels"]["7"]}
    assert f"{f7['mlb']['rate'] * 100:.1f}%" in f["funnel"]["observed"]
    assert f"{numbers['analysis_signings']:,}" in f["market-composition"]["observed"]


def test_app_data_consistent_with_numbers(numbers):
    meta = json.loads((APP_DATA / "meta.json").read_text())
    players = json.loads((APP_DATA / "players.json").read_text())
    assert meta["signings"] == numbers["analysis_signings"] == len(players["rows"])
    market = json.loads((APP_DATA / "market.json").read_text())
    assert len(market["rows"]) == numbers["analysis_signings"]
    assert sum(1 for r in market["rows"] if r[5] is not None) == numbers["disclosed_bonuses"]


def test_stratified_sample_spot_check(df):
    """Known, independently verifiable records (MLB transaction log + MLB.com trackers)."""
    vg = df[df.mlbam_id == 665489].iloc[0]  # Vladimir Guerrero Jr.
    assert vg.signing_org == "Toronto Blue Jays" and vg.signing_date == "2015-07-02"
    assert vg.reported_bonus_usd == 3_900_000 and vg.highest_level == 7
    edlc = df[df.mlbam_id == 682829].iloc[0]  # Elly De La Cruz: no tracker bonus, reached MLB
    assert np.isnan(edlc.reported_bonus_usd) and edlc.highest_level == 7
    lesser = df[(df.highest_level <= 2) & (df.period_open_year == 2016)]
    assert len(lesser) > 300, "lesser-known players are present, not only prospects of note"


def test_analysis_window_matches_sustained_coverage(numbers):
    """The analysis window must start at the first period from which coverage stays comprehensive."""
    from research.analysis.dataset import FIRST_COMPREHENSIVE_PERIOD

    cov = numbers["coverage_by_period"]
    comprehensive = [r["period_open_year"] for r in cov if r["coverage_class"].startswith("Relatively")]
    assert min(comprehensive) == FIRST_COMPREHENSIVE_PERIOD
    assert comprehensive == sorted(r["period_open_year"] for r in cov if r["period_open_year"] >= FIRST_COMPREHENSIVE_PERIOD)


def test_both_2020_conventions_use_the_same_players(numbers):
    for h in ("3", "5", "7"):
        play = {r["milestone"]: r for r in numbers["funnels"][h]}
        cal = {r["milestone"]: r for r in numbers["funnels_calendar"][h]}
        assert all(play[m]["n"] == cal[m]["n"] for m in play)
        # Counting 2020 as a season can only shorten windows, so rates cannot rise.
        assert all(cal[m]["rate"] <= play[m]["rate"] + 1e-12 for m in play)


def test_prominence_groups_are_not_mislabeled(df):
    ranked = df[df.acquisition_group == "Ranked Top 30/50"]
    assert ranked.ranked_at_signing.all()
    unranked_reported = df[df.acquisition_group == "Reported $300K+ (unranked)"]
    assert (~unranked_reported.ranked_at_signing.astype(bool)).all() and unranked_reported.reported_bonus_usd.notna().all()


def test_playing_time_measured_inside_fixed_window(df):
    e = df[(df.period_open_year.between(2015, 2018)) & (df.eligible_7 == True)]  # noqa: E712
    assert (e.mlb_pt_within_7 <= e.mlb_playing_time + 1e-9).all()
    assert (e.mlb_pt_within_7_cal <= e.mlb_pt_within_7 + 1e-9).all()
