"""Static figures for the research report (matplotlib).

Style: one accent hue (blue) for single-series charts, an ordinal blue ramp for ordered
categories (bonus tiers, milestones), the validated categorical order for identity, thin marks,
solid hairline grids, text in neutral inks, and no dual axes.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common.config import FIGURES  # noqa: E402

ACCENT = "#257de0"
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
ORDINAL = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96"]
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
NEUTRAL = "#9c9c9c"

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 10, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2,
    "axes.titlesize": 11.5, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlelocation": "left",
    "axes.titlepad": 12, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "figure.dpi": 150, "savefig.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
    "text.parse_math": False,  # "$300K-$499K" must render literally, not as math markup
})


def _save(fig, name):
    fig.savefig(FIGURES / f"{name}.png", facecolor="white")
    plt.close(fig)


def _pct_axis(ax, axis="y"):
    fmt = matplotlib.ticker.PercentFormatter(1.0, decimals=0)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def make_figures(n: dict, a: pd.DataFrame) -> None:
    # 1. Coverage audit
    cap = pd.DataFrame(n["debut_capture"])
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    ax.plot(cap.debut_season, cap.capture_rate, color=ACCENT, lw=2, marker="o", ms=5, mec="white", mew=1.5)
    ax.axhline(0.85, color=NEUTRAL, lw=1)
    ax.text(cap.debut_season.min(), 0.865, "0.85 threshold", color=INK2, fontsize=8.5)
    ax.set_ylim(0, 1.05)
    _pct_axis(ax)
    ax.set_xlabel("Debut season of internationally born, undrafted players")
    ax.set_ylabel("Share with a recorded signing")
    ax.set_title("Transaction-log coverage is comprehensive from the 2016 debut class onward")
    _save(fig, "fig01_coverage")

    # 2. Market composition by period
    shares = a.groupby(["period_open_year", "period_label"]).market.value_counts(normalize=True).unstack(fill_value=0)
    labels = [p for _, p in shares.index]
    other = 1 - shares[["Dominican Republic", "Venezuela"]].sum(axis=1)
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    x = np.arange(len(labels))
    for i, (name, s) in enumerate([("Dominican Republic", shares["Dominican Republic"]), ("Venezuela", shares["Venezuela"]),
                                   ("All other birth countries", other)]):
        ax.plot(x, s.values, color=CAT[i], lw=2, marker="o", ms=4.5, mec="white", mew=1.2, label=name)
        ax.text(x[-1] + 0.15, s.values[-1], name, color=INK2, fontsize=8.5, va="center")
    ax.set_xticks(x, labels, rotation=45, ha="right")
    ax.set_ylim(0, 0.65)
    _pct_axis(ax)
    ax.set_ylabel("Share of recorded signings")
    ax.set_xlim(-0.3, len(labels) + 2.2)
    ax.legend(loc="upper right", fontsize=8.5, ncol=3, bbox_to_anchor=(1.0, 1.02))
    ax.set_title("Market composition of recorded signings by signing period")
    _save(fig, "fig02_market_share")

    # 3. Documented bonus commitments vs initial pools
    ps = pd.DataFrame(n["pool_share"])
    lab = {2018: "2018-19", 2019: "2019-20", 2021: "2020-21", 2022: "2021-22", 2023: "2023", 2024: "2024", 2025: "2025", 2026: "2026"}
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    xx = np.arange(len(ps))
    ax.bar(xx, ps.documented_share_of_pools, width=0.45, color=ACCENT, label="All reported $300K+ signings")
    ax.bar(xx, ps.ranked_share_of_pools, width=0.45, color="#0f4a96", label="Ranked Top 30/50 only")
    for xi, v in zip(xx, ps.documented_share_of_pools):
        ax.text(xi, v + 0.015, f"{v:.0%}", ha="center", fontsize=8.5, color=INK)
    ax.set_xticks(xx, [lab.get(int(y), str(y)) for y in ps.period_open_year])
    ax.set_ylim(0, 1)
    _pct_axis(ax)
    ax.set_ylabel("Share of league-wide initial pools")
    ax.legend(loc="upper left", fontsize=8.5)
    ax.set_title("Reported bonuses account for at least half of all initial pool money")
    _save(fig, "fig03_pool_share")

    # 4. Signing timing
    tg = pd.DataFrame(n["timing_by_group"])
    curve = a.copy()
    curve["group"] = np.select([curve.ranked_at_signing, curve.reported_bonus_usd.notna()],
                               ["Ranked Top 30/50", "Reported $300K+ (unranked)"], "Bonus not reported")
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    days = np.arange(0, 335)
    for i, g in enumerate(["Ranked Top 30/50", "Reported $300K+ (unranked)", "Bonus not reported"]):
        d = curve[curve.group == g].days_from_period_open.values
        ax.step(days, [(d <= k).mean() for k in days], where="post", color=CAT[i], lw=2, label=f"{g} (n={len(d):,})")
    ax.set_xlabel("Days after the signing period opened")
    ax.set_ylabel("Share of signings completed")
    ax.set_ylim(0, 1.02)
    _pct_axis(ax)
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("Higher-profile signings are completed on opening day")
    _save(fig, "fig04_timing")

    # 5. Milestone funnel (7 seasons)
    f7 = pd.DataFrame(n["funnels"]["7"])
    fig, ax = plt.subplots(figsize=(7.5, 3.0))
    y = np.arange(len(f7))[::-1]
    ax.barh(y, f7.rate, height=0.5, color=ORDINAL[:len(f7)])
    for yi, (r, lo, hi) in zip(y, zip(f7.rate, f7.ci_low, f7.ci_high)):
        ax.text(r + 0.01, yi, f"{r:.1%}", va="center", fontsize=9, color=INK)
    ax.set_yticks(y, f7.label)
    ax.set_xlim(0, 0.5)
    _pct_axis(ax, "x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(f"Share of {int(f7.n.iloc[0]):,} players signed 2015-16 to 2018-19")
    ax.set_title("Highest level reached within seven playable seasons")
    _save(fig, "fig05_funnel")

    # 6. Bonus tiers (AA within 5)
    t = pd.DataFrame(n["tiers"])
    t5 = t[t.outcome == "aa_5"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    xx = np.arange(len(t5))
    colors = ORDINAL[:4] + [NEUTRAL]
    ax.bar(xx, t5.rate, width=0.45, color=colors)
    ax.errorbar(xx, t5.rate, yerr=[t5.rate - t5.ci_low, t5.ci_high - t5.rate], fmt="none", ecolor=INK2, elinewidth=1, capsize=3)
    for xi, (r, nn) in enumerate(zip(t5.rate, t5.n)):
        ax.text(xi, t5.ci_high[xi] + 0.02, f"{r:.0%}\nn={nn:,}", ha="center", fontsize=8.5, color=INK)
    ax.set_xticks(xx, t5.bonus_group)
    ax.set_ylim(0, 0.75)
    _pct_axis(ax)
    ax.set_ylabel("Reached Double-A within 5 seasons")
    ax.set_title("Development rate by reported bonus (2018-19 to 2021-22 signing periods)")
    _save(fig, "fig06_bonus_tiers")

    # 7. Cohort trend
    c5 = pd.DataFrame(n["by_cohort"]["aa_5"])
    c7 = pd.DataFrame(n["by_cohort"]["mlb_7"])
    c5c = pd.DataFrame(n["by_cohort_calendar"]["aa_5"]).set_index("period_label")
    c7c = pd.DataFrame(n["by_cohort_calendar"]["mlb_7"]).set_index("period_label")
    fig, axes = plt.subplots(1, 2, figsize=(7.5, 3.2), sharey=False)
    for ax, c, cc, title in ((axes[0], c5, c5c, "Double-A within 5 seasons"), (axes[1], c7, c7c, "MLB within 7 seasons")):
        xx = np.arange(len(c))
        ax.errorbar(xx, c.rate, yerr=[c.rate - c.ci_low, c.ci_high - c.rate], fmt="o", color=ACCENT, ecolor=AXIS,
                    elinewidth=1.5, ms=6, mec="white", mew=1.5, label="2020 skipped")
        alt = [cc.loc[p, "rate"] if p in cc.index and cc.loc[p, "share_spanning_2020"] > 0.5 else np.nan for p in c.period_label]
        ax.plot(xx, alt, "o", mfc="white", mec=INK2, mew=1.5, ms=6, label="2020 counted")
        ax.set_xticks(xx, c.period_label, rotation=45, ha="right")
        ax.set_ylim(0, max(c.ci_high) * 1.25)
        _pct_axis(ax)
        ax.set_title(title, fontsize=10)
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("Development rates by signing class (95% intervals), both ways of counting 2020", x=0.01, ha="left", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    _save(fig, "fig07_cohorts")

    # 8. Market outcomes (AA within 5, n >= 30)
    bm = pd.DataFrame(n["by_market"]["aa_5"])
    bm = bm[~bm.suppressed].sort_values("rate")
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    y = np.arange(len(bm))
    ax.errorbar(bm.rate, y, xerr=[bm.rate - bm.ci_low, bm.ci_high - bm.rate], fmt="o", color=ACCENT, ecolor=AXIS,
                elinewidth=1.5, ms=6, mec="white", mew=1.5)
    ax.set_yticks(y, [f"{m} (n={k:,})" for m, k in zip(bm.market, bm.n)])
    _pct_axis(ax, "x")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Reached Double-A within 5 seasons (95% interval)")
    ax.set_title("Outcomes by birth country describe who was signed, not inherent talent")
    _save(fig, "fig08_market_outcomes")

    # 9. Model calibration (AA within 5, out-of-time)
    cal = pd.DataFrame(n["model_calibration"]["aa_5_out_of_time"])
    fig, ax = plt.subplots(figsize=(4.2, 4.0))
    ax.plot([0, 0.35], [0, 0.35], color=AXIS, lw=1)
    ax.plot(cal.mean_pred, cal.observed, color=ACCENT, lw=2, marker="o", ms=6, mec="white", mew=1.5)
    ax.set_xlim(0, 0.35)
    ax.set_ylim(0, 0.35)
    _pct_axis(ax)
    _pct_axis(ax, "x")
    ax.set_xlabel("Predicted probability (bin mean)")
    ax.set_ylabel("Observed rate")
    ax.set_title("Calibration: Double-A within 5 seasons")
    _save(fig, "fig09_calibration")

    # 10. Planner default strategies
    pdf = n["planner_default"]
    names = [m["name"] for m in pdf["markets"]]
    strat = pdf["strategies"]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    width = 0.15
    xx = np.arange(len(names))
    for i, s in enumerate(strat):
        ax.bar(xx + (i - 2) * width, s["days"], width=width * 0.9, color=CAT[i], label=f"{s['strategy']} ({s['relative_value']:.0%})")
    ax.set_xticks(xx, [m.replace("Dominican Republic", "Dominican Rep.") for m in names], rotation=20, ha="right")
    ax.set_ylabel("Scout-days allocated")
    ax.legend(fontsize=8, ncol=2, loc="upper right")
    ax.set_title("Default hypothetical scenario: allocation by strategy (modeled value vs. optimized)")
    _save(fig, "fig10_planner")
