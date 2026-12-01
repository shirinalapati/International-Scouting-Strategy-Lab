"""Ranked-prospect dataset: MLB Pipeline lists + signing-tracker bonuses, linked to the signing log.

Steps
1. Link tracker entries to archived Pipeline lists (research/matching/identity.py).
2. Tracker entries that are not on the archived list (lists are revised over time) are matched to
   the transaction log by name, signing club and signing period. Exact unique name matches whose
   listed country differs from the birth country are accepted and flagged: they are players
   born in one country and signed out of another (e.g. born in Canada, signed out of the D.R.).
3. One reported bonus per prospect is resolved with documented precedence
   (research/cleaning/bonuses.py). Bonuses extracted from scouting-bio text are kept for audit but
   are not used in analysis (they agreed with tracker values in only 88% of overlapping cases).
"""

from __future__ import annotations

import pandas as pd

from research.cleaning.bonuses import resolve_bonuses
from research.cleaning.normalize import name_similarity, normalize_country
from research.common.config import INTERIM, PROCESSED, ROOT
from research.common.teams import org_from_nickname
from research.matching.identity import link_article_reports


def _rescue_with_transaction_log(linked: pd.DataFrame, signings: pd.DataFrame, rankings: pd.DataFrame) -> pd.DataFrame:
    linked = linked.copy()
    rk = rankings.assign(full_name=rankings.first_name.fillna("") + " " + rankings.last_name.fillna(""))
    for idx, a in linked[linked.match_confidence.isin(["unmatched", "ambiguous"])].iterrows():
        pool = rk[rk.list_year == a.list_year]
        # (a) exact, unique name on the archived list -> accept; record the country difference.
        sims = [(name_similarity(a["name"], n), mid) for n, mid in zip(pool.full_name, pool.mlbam_id)]
        exact = [mid for s, mid in sims if s == 1.0]
        near = [mid for s, mid in sims if 0.75 <= s < 1.0]
        if len(exact) == 1 and not near:
            linked.loc[idx, ["mlbam_id", "match_method", "match_confidence"]] = [
                int(exact[0]), "exact unique name within list year (listed country differs from birth country)", "medium"
            ]
            continue
        # (b) match to the transaction log: same organization, same signing period, name agreement.
        org = org_from_nickname(a.club)
        cand = signings[signings.period_open_year == a.list_year]
        if org is not None:
            cand = cand[cand.signing_org_id == org]
        if not len(cand):
            continue
        scored = cand.assign(sim=[name_similarity(a["name"], n) for n in cand.player_name]).sort_values("sim", ascending=False)
        best = scored.iloc[0]
        second = scored.iloc[1].sim if len(scored) > 1 else 0.0
        if org is not None and best.sim >= 0.75 and best.sim - second >= 0.15:
            linked.loc[idx, ["mlbam_id", "match_method", "match_confidence", "name_similarity"]] = [
                int(best.mlbam_id), "tracker name + club + signing period matched to transaction log", "medium", float(best.sim)
            ]
    linked["mlbam_id"] = pd.to_numeric(linked["mlbam_id"], errors="coerce").astype("Int64")
    return linked


def _apply_reviewed_matches(linked: pd.DataFrame) -> pd.DataFrame:
    """Apply manually reviewed links (config/manual_matches.csv) to still-unmatched entries.

    Each reviewed link records its evidence: a name variant plus agreement on club, signing date
    or period, and the absence of any other candidate.
    """
    path = ROOT / "config" / "manual_matches.csv"
    if not path.exists():
        return linked
    reviewed = pd.read_csv(path)
    linked = linked.copy()
    for _, m in reviewed.iterrows():
        sel = (linked.list_year == m.list_year) & (linked["rank"] == m["rank"]) & linked.match_confidence.isin(["unmatched", "ambiguous"])
        linked.loc[sel, "mlbam_id"] = int(m.mlbam_id)
        linked.loc[sel, "match_method"] = "reviewed: " + m.evidence
        linked.loc[sel, "match_confidence"] = "reviewed"
    linked["mlbam_id"] = pd.to_numeric(linked["mlbam_id"], errors="coerce").astype("Int64")
    return linked


def build_ranked(signings: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rankings = pd.read_parquet(INTERIM / "pipeline_rankings.parquet")
    articles = pd.read_parquet(INTERIM / "bonus_reports_articles.parquet")
    linked = link_article_reports(articles, rankings)
    linked = _rescue_with_transaction_log(linked, signings, rankings)
    linked = _apply_reviewed_matches(linked)

    # Tracker entries linked to players who are not on the archived list become extra ranked rows,
    # carrying the contemporaneous tracker rank.
    on_list = set(zip(rankings.list_year, rankings.mlbam_id))
    extra = linked[linked.mlbam_id.notna() & ~pd.Series(list(zip(linked.list_year, linked.mlbam_id))).isin(on_list).values]
    extra = extra.drop_duplicates(["list_year", "mlbam_id"])
    sig_by_id = signings.drop_duplicates("mlbam_id").set_index("mlbam_id")
    extra_rows = pd.DataFrame({
        "list_year": extra.list_year.values,
        "rank": extra["rank"].values,
        "mlbam_id": extra.mlbam_id.astype(int).values,
        "first_name": [sig_by_id.first_name.get(i) for i in extra.mlbam_id.astype(int)],
        "last_name": [sig_by_id.last_name.get(i) for i in extra.mlbam_id.astype(int)],
        "birth_country": [sig_by_id.birth_country.get(i) for i in extra.mlbam_id.astype(int)],
        "position": extra.position.values,
        "signed_note": None,
        "bios_json": "[]",
        "source_url": extra.source_url.values,
        "list_size": [30 if y < 2022 else 50 for y in extra.list_year],
    })
    all_ranked = pd.concat([rankings, extra_rows], ignore_index=True)
    resolved, audit = resolve_bonuses(all_ranked, linked)
    resolved["on_archived_list"] = [(y, m) in on_list for y, m in zip(resolved.list_year, resolved.mlbam_id)]

    s = signings.set_index("mlbam_id")
    resolved["in_transaction_scope"] = resolved.mlbam_id.isin(s.index)
    resolved["log_period_open_year"] = resolved.mlbam_id.map(s.period_open_year)
    resolved["log_signing_org_id"] = resolved.mlbam_id.map(s.signing_org_id)
    resolved["log_signing_date"] = resolved.mlbam_id.map(s.signing_date)
    resolved["club_consistent"] = (
        resolved.tracker_club_org.isna() | resolved.log_signing_org_id.isna()
        | (resolved.tracker_club_org == resolved.log_signing_org_id)
    )
    resolved["birth_country_norm"] = resolved.birth_country_list.map(normalize_country)
    # Analysis bonus: tracker-reported only (bio-text values stay in the audit table), and only when
    # the tracker's club agrees with the club in the transaction log (a deal reported with one club
    # but completed with another cannot be trusted).
    resolved["analysis_bonus_usd"] = resolved.reported_bonus_usd.where(
        (resolved.bonus_source == "MLB.com signing tracker") & resolved.club_consistent
    )
    resolved["bonus_disclosed"] = resolved.analysis_bonus_usd.notna()
    linked.to_parquet(INTERIM / "bonus_reports_linked.parquet", index=False)
    resolved.to_parquet(INTERIM / "ranked_prospects.parquet", index=False)
    audit.to_parquet(INTERIM / "bonus_audit.parquet", index=False)
    return resolved, linked, audit


def attach_ranked_to_signings(signings: pd.DataFrame, ranked: pd.DataFrame) -> pd.DataFrame:
    """Flag signings of players ranked for their own signing period and attach reported bonuses."""
    r = ranked.sort_values(["mlbam_id", "list_year"])
    same = r.merge(
        signings[["mlbam_id", "period_open_year"]], left_on=["mlbam_id", "list_year"],
        right_on=["mlbam_id", "period_open_year"], how="inner",
    ).drop_duplicates("mlbam_id")
    out = signings.copy()
    m = same.set_index("mlbam_id")
    out["ranked_at_signing"] = out.mlbam_id.isin(m.index)
    out["pipeline_rank"] = out.mlbam_id.map(m["rank"])
    out["pipeline_list_size"] = out.mlbam_id.map(m["list_size"])
    out["reported_bonus_usd"] = out.mlbam_id.map(m["analysis_bonus_usd"])
    out["bonus_source_url"] = out.mlbam_id.map(m["bonus_source_url"]).where(out.reported_bonus_usd.notna())
    out["bonus_club_consistent"] = out.mlbam_id.map(m["club_consistent"])
    out["bonus_disclosure_status"] = "Not publicly reported in sources used"
    out.loc[out.reported_bonus_usd.notna(), "bonus_disclosure_status"] = "Reported (MLB.com signing tracker)"
    out.loc[out.ranked_at_signing & out.reported_bonus_usd.isna(), "bonus_disclosure_status"] = "Ranked; bonus not reported"
    ever = set(ranked.mlbam_id.dropna().astype(int))
    out["ranked_any_year"] = out.mlbam_id.isin(ever)
    return out


def link_threshold_reports(signings: pd.DataFrame) -> pd.DataFrame:
    """Link "$300,000 or more" tracker entries to signing records (name + club + signing period).

    Rule: same organization and signing period, best token-name similarity >= 0.75 and at least
    0.15 ahead of the next candidate. Entries without a unique match stay unlinked (audited).
    """
    th = pd.read_parquet(INTERIM / "bonus_reports_threshold.parquet")
    th["org_id"] = th.club.map(org_from_nickname)
    out = []
    for _, a in th.iterrows():
        rec = a.to_dict()
        rec.update({"mlbam_id": None, "match_confidence": "unmatched", "name_similarity": None})
        cand = signings[(signings.period_open_year == a.list_year) & (signings.signing_org_id == a.org_id)]
        if len(cand) and isinstance(a["name"], str):
            sc = cand.assign(sim=[name_similarity(a["name"], n) for n in cand.player_name]).sort_values("sim", ascending=False)
            best, second = sc.iloc[0], (sc.iloc[1].sim if len(sc) > 1 else 0.0)
            if best.sim >= 0.75 and best.sim - second >= 0.15:
                rec.update({"mlbam_id": int(best.mlbam_id), "name_similarity": float(best.sim),
                            "match_confidence": "high" if best.sim == 1.0 else "medium"})
            elif best.sim >= 0.75:
                rec["match_confidence"] = "ambiguous"
        out.append(rec)
    res = pd.DataFrame(out)
    res["mlbam_id"] = pd.to_numeric(res.mlbam_id, errors="coerce").astype("Int64")
    res.to_parquet(INTERIM / "bonus_reports_threshold_linked.parquet", index=False)
    return res


def attach_threshold_bonuses(signings: pd.DataFrame, linked_th: pd.DataFrame) -> pd.DataFrame:
    out = signings.copy()
    ok = linked_th[linked_th.mlbam_id.notna() & linked_th.amount_usd.notna() & ~linked_th.amount_malformed]
    ok = ok.drop_duplicates("mlbam_id")
    amt = ok.set_index("mlbam_id")["amount_usd"]
    url = ok.set_index("mlbam_id")["source_url"]
    fill = out.reported_bonus_usd.isna() & out.mlbam_id.isin(amt.index)
    out.loc[fill, "reported_bonus_usd"] = out.loc[fill, "mlbam_id"].map(amt)
    out.loc[fill, "bonus_source_url"] = out.loc[fill, "mlbam_id"].map(url)
    out.loc[fill, "bonus_disclosure_status"] = "Reported (MLB.com $300K+ list)"
    out["on_threshold_list"] = out.mlbam_id.isin(amt.index)
    # Periods with a "$300,000 or more" list: for those, a signing absent from both lists most
    # likely received less than $300,000, but that is not confirmed and is never imputed.
    out["threshold_list_period"] = out.period_open_year.isin(sorted(linked_th.list_year.unique()))
    return out
