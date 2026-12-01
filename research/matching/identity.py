"""Player identity resolution for ranked prospects and reported bonuses.

Signing records from the transaction log and the ranked prospect lists both carry the MLBAM
person id, so most linkage is exact. Name matching is needed only for tracker entries that do
not embed a player link. Matching never relies on the name alone when it is ambiguous:

1. ``exact``   - the tracker entry links to the player's MLBAM page.
2. ``high``    - same list year and rank as a ranked prospect, and the names agree
                 (token similarity >= 0.67, which tolerates dropped middle or maternal names).
3. ``medium``  - unique best name match within the same list year (similarity >= 0.75 and at
                 least 0.15 ahead of the next candidate), with a consistent country.
4. ``ambiguous`` / ``unmatched`` - kept in the audit table for review, never used for analysis.
"""

from __future__ import annotations

import pandas as pd

from research.cleaning.normalize import name_similarity, normalize_country


def _full_name(row) -> str:
    return " ".join(x for x in [row.get("first_name"), row.get("last_name")] if isinstance(x, str))


def link_article_reports(articles: pd.DataFrame, rankings: pd.DataFrame) -> pd.DataFrame:
    rk = rankings.copy()
    rk["full_name"] = rk.apply(_full_name, axis=1)
    by_year = {y: g for y, g in rk.groupby("list_year")}
    out = []
    for _, a in articles.iterrows():
        rec = a.to_dict()
        rec.update({"mlbam_id": None, "match_method": None, "match_confidence": "unmatched",
                    "name_similarity": None, "matched_ranked_name": None, "match_candidates": None})
        pool = by_year.get(a["list_year"])
        if pd.notna(a.get("linked_mlbam_id")):
            rec.update({"mlbam_id": int(a["linked_mlbam_id"]), "match_method": "tracker link to MLBAM player page",
                        "match_confidence": "exact"})
            if pool is not None:
                hit = pool[pool.mlbam_id == int(a["linked_mlbam_id"])]
                if len(hit):
                    rec["matched_ranked_name"] = hit.iloc[0]["full_name"]
                    rec["name_similarity"] = name_similarity(a["name"], hit.iloc[0]["full_name"])
            out.append(rec)
            continue
        if pool is None:
            out.append(rec)
            continue
        if pd.notna(a.get("rank")):
            cand = pool[pool["rank"] == int(a["rank"])]
            if len(cand):
                c = cand.iloc[0]
                sim = name_similarity(a["name"], c["full_name"])
                if sim >= 0.67:
                    rec.update({"mlbam_id": int(c["mlbam_id"]), "match_method": "list year + rank, name verified",
                                "match_confidence": "high", "name_similarity": sim,
                                "matched_ranked_name": c["full_name"]})
                    out.append(rec)
                    continue
        sims = pool.assign(sim=[name_similarity(a["name"], n) for n in pool.full_name]).sort_values("sim", ascending=False)
        best = sims.iloc[0]
        second = sims.iloc[1]["sim"] if len(sims) > 1 else 0.0
        art_country = normalize_country(a.get("country_raw"))
        rk_country = normalize_country(best.get("birth_country"))
        country_ok = art_country is None or rk_country is None or art_country == rk_country
        if best["sim"] >= 0.75 and best["sim"] - second >= 0.15 and country_ok:
            rec.update({"mlbam_id": int(best["mlbam_id"]), "match_method": "unique name match within list year",
                        "match_confidence": "medium", "name_similarity": float(best["sim"]),
                        "matched_ranked_name": best["full_name"]})
        elif best["sim"] >= 0.75:
            rec.update({"match_confidence": "ambiguous", "name_similarity": float(best["sim"]),
                        "match_candidates": "; ".join(sims.head(3).full_name)})
        out.append(rec)
    res = pd.DataFrame(out)
    res["mlbam_id"] = pd.to_numeric(res["mlbam_id"], errors="coerce").astype("Int64")
    return res
