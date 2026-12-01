"""Module D: chronological validation of simple, interpretable signing-time models.

Prediction timestamp: the signing date. Features are restricted to information public at or
before signing: age, position, birth-country market, signing-period era, whether the player was
on MLB Pipeline's pre-period ranking, the reported bonus (log; with a not-reported indicator) and
whether he signed on opening day. Because the bonus and timing reflect the completed acquisition,
these are *signing-time* models, not pre-acquisition forecasts.

Two validation designs
1. Real-time expanding window (primary). Target: reached High-A within 3 seasons. For each test
   signing period, training uses only cohorts whose 3-season outcome was already observable at the
   test period's opening date. This mimics what an analyst could actually have fit at the time.
2. Out-of-time forward chaining (secondary). Targets: Double-A within 5 seasons, MLB within 7.
   Training cohorts precede the test cohort, but their long-horizon outcomes would NOT yet have
   been observable at the test cohort's signing date. These results describe whether relationships
   are stable across cohorts, not real-time deployability.

All preprocessing (scaling, one-hot levels, regularization strength) is fit on training data only.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from research.cleaning.periods import nth_playable_season
from research.common.config import load_config

NUMERIC = ["signing_age", "log_bonus", "bonus_reported"]
CATEGORICAL_BASE = ["position_m", "era", "ranked", "opening_day_s"]
MARKET = ["market_m"]


def prepare(a: pd.DataFrame) -> pd.DataFrame:
    d = a.copy()
    d["position_m"] = d.position_group.fillna("Position player").replace({"Two-way": "Position player"})
    d["era"] = d.period_era
    d["ranked"] = np.where(d.ranked_at_signing, "ranked", "unranked")
    d["opening_day_s"] = np.where(d.opening_day, "opening_day", "later")
    d["bonus_reported"] = d.reported_bonus_usd.notna().astype(float)
    d["log_bonus"] = np.log(d.reported_bonus_usd.fillna(1.0))
    big = d.market.value_counts()
    d["market_m"] = np.where(d.market.map(big) >= 150, d.market, "Other")
    return d


def make_model(features_cat: list[str]) -> GridSearchCV:
    pre = ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore", drop=None), features_cat),
    ])
    pipe = Pipeline([("pre", pre), ("lr", LogisticRegression(max_iter=2000))])
    return pipe


def fit_tuned(train: pd.DataFrame, target: str, features_cat: list[str], seed: int) -> Pipeline:
    """L2-regularized logistic regression; C chosen by grouped CV over training cohorts only."""
    pipe = make_model(features_cat)
    groups = train.period_open_year.values
    n_groups = len(np.unique(groups))
    if n_groups >= 3:
        cv = GroupKFold(n_splits=min(4, n_groups))
        search = GridSearchCV(pipe, {"lr__C": [0.01, 0.03, 0.1, 0.3, 1.0, 3.0]}, scoring="neg_log_loss", cv=cv)
        search.fit(train, train[target].astype(int), groups=groups)
        return search.best_estimator_
    pipe.set_params(lr__C=0.3)
    pipe.fit(train, train[target].astype(int))
    return pipe


def metrics(y: np.ndarray, p: np.ndarray, base: float) -> dict:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    b = brier_score_loss(y, p)
    b0 = brier_score_loss(y, np.full_like(p, base))
    return {
        "n": int(len(y)), "events": int(y.sum()), "brier": b, "brier_baseline": b0,
        "brier_skill": 1 - b / b0 if b0 > 0 else np.nan,
        "log_loss": log_loss(y, p, labels=[0, 1]), "log_loss_baseline": log_loss(y, np.full_like(p, base), labels=[0, 1]),
        "auc": roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan,
        "mean_pred": float(p.mean()), "observed_rate": float(y.mean()),
    }


def calibration_bins(y: np.ndarray, p: np.ndarray, bins: int = 8) -> pd.DataFrame:
    q = np.unique(np.quantile(p, np.linspace(0, 1, bins + 1)))
    idx = np.clip(np.digitize(p, q[1:-1]), 0, len(q) - 2)
    rows = []
    for i in range(len(q) - 1):
        m = idx == i
        if m.sum():
            rows.append({"bin": i, "n": int(m.sum()), "mean_pred": float(p[m].mean()), "observed": float(y[m].mean())})
    return pd.DataFrame(rows)


def period_opening(d: pd.DataFrame) -> dict[int, date]:
    return {y: (date(y, 7, 2) if era == "July 2" else date(y, 1, 15))
            for y, era in d.groupby("period_open_year").period_era.first().items()}


def observable_mask(d: pd.DataFrame, horizon: int, test_year: int, opening: dict[int, date]) -> pd.Series:
    """Training rows whose horizon season was complete before the test period opened."""
    last_done = opening[test_year].year - 1  # last affiliated season completed before opening day
    hs = d.first_playable_season.map(lambda f: nth_playable_season(int(f), horizon))
    return (d.period_open_year < test_year) & (hs <= last_done)


def realtime_splits(d: pd.DataFrame, horizon: int) -> list[tuple[int, list[int]]]:
    """(test period, training periods) where at least two earlier cohorts have observable outcomes.

    Observability is applied per player (``observable_mask``), so a recent cohort contributes only
    the players whose outcome window had closed by the test period's opening day.
    """
    opening = period_opening(d)
    splits = []
    for test in sorted(opening):
        m = observable_mask(d, horizon, test, opening)
        train = sorted(d.loc[m, "period_open_year"].unique())
        if len(train) >= 2:
            splits.append((test, [int(y) for y in train]))
    return splits


def evaluate(a: pd.DataFrame, target_ms: str, horizon: int, design: str, seed: int) -> dict:
    d = prepare(a[a[f"eligible_{horizon}"] == True])  # noqa: E712
    target = f"reached_{target_ms}_by_{horizon}"
    d = d.dropna(subset=[target])
    d[target] = d[target].astype(int)
    periods = sorted(d.period_open_year.unique())
    if design == "realtime":
        splits = realtime_splits(d, horizon)
    else:
        splits = [(t, [y for y in periods if y < t]) for t in periods[2:]]
    fold_rows, preds = [], []
    opening = period_opening(d)
    for test, train_years in splits:
        if design == "realtime":
            tr = d[observable_mask(d, horizon, test, opening)]
        else:
            tr = d[d.period_open_year.isin(train_years)]
        te = d[d.period_open_year == test]
        base = tr[target].mean()
        prom = fit_tuned(tr, target, ["ranked", "opening_day_s"], seed)
        full_nomkt = fit_tuned(tr, target, CATEGORICAL_BASE, seed)
        full_mkt = fit_tuned(tr, target, CATEGORICAL_BASE + MARKET, seed)
        y = te[target].values
        out = {"base": np.full(len(te), base),
               "prominence": prom.predict_proba(te)[:, 1],
               "signing_time": full_nomkt.predict_proba(te)[:, 1],
               "signing_time_plus_market": full_mkt.predict_proba(te)[:, 1]}
        for name, p in out.items():
            m = metrics(y, p, base)
            m.update({"test_period": int(test), "train_periods": ",".join(map(str, train_years)), "model": name})
            fold_rows.append(m)
        preds.append(te[["mlbam_id", "period_open_year", "market_m", "position_m", target]].assign(
            **{f"p_{k}": v for k, v in out.items()}))
    folds = pd.DataFrame(fold_rows)
    allp = pd.concat(preds, ignore_index=True) if preds else pd.DataFrame()
    pooled = []
    rng = np.random.default_rng(seed)
    if len(allp):
        y = allp[target].values
        for name in ["base", "prominence", "signing_time", "signing_time_plus_market"]:
            m = metrics(y, allp[f"p_{name}"].values, float(np.mean(allp["p_base"])))
            m["model"] = name
            pooled.append(m)
        # Bootstrap CI for the market increment (difference in Brier score; negative = market helps).
        diffs = []
        for _ in range(1000):
            i = rng.integers(0, len(allp), len(allp))
            diffs.append(brier_score_loss(y[i], allp.p_signing_time_plus_market.values[i])
                         - brier_score_loss(y[i], allp.p_signing_time.values[i]))
        market_delta = (float(np.mean(diffs)), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5)))
        calib = calibration_bins(y, allp.p_signing_time.values)
        subgroup = []
        for col in ("market_m", "position_m"):
            for g, gd in allp.groupby(col):
                if len(gd) >= 100 and 0 < gd[target].sum() < len(gd):
                    subgroup.append({"group_var": col, "group": g, "n": len(gd),
                                     "auc": roc_auc_score(gd[target], gd.p_signing_time),
                                     "mean_pred": gd.p_signing_time.mean(), "observed": gd[target].mean()})
    else:
        market_delta, calib, subgroup = (np.nan, np.nan, np.nan), pd.DataFrame(), []
    return {"target": target, "design": design, "folds": folds, "pooled": pd.DataFrame(pooled),
            "market_brier_delta": market_delta, "calibration": calib, "subgroups": pd.DataFrame(subgroup)}


def run_all(a: pd.DataFrame) -> dict:
    seed = load_config()["project"]["random_seed"]
    return {
        "high_a_3_realtime": evaluate(a, "high_a", 3, "realtime", seed),
        "aa_5_out_of_time": evaluate(a, "aa", 5, "out_of_time", seed),
        "mlb_7_out_of_time": evaluate(a, "mlb", 7, "out_of_time", seed),
    }
