"""Fetch biographies and affiliated statistics for every in-scope signing and ranked prospect.

Incremental: a registry of already-requested person ids is kept per request type, so re-running
after the signing table grows only requests the new players. Responses are also cached on disk.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from research.acquisition.people import fetch_bios, fetch_stats, save
from research.common.config import INTERIM


def _registry(name: str) -> Path:
    return INTERIM / f"requested_ids_{name}.txt"


def _load_ids(name: str) -> set[int]:
    p = _registry(name)
    return {int(x) for x in p.read_text().split()} if p.exists() else set()


def _save_ids(name: str, ids: set[int]) -> None:
    _registry(name).write_text("\n".join(str(i) for i in sorted(ids)))


def incremental(name: str, ids: set[int], fetch) -> pd.DataFrame:
    path = INTERIM / f"{name}.parquet"
    done = _load_ids(name)
    existing = pd.read_parquet(path) if path.exists() else pd.DataFrame()
    if not done and len(existing):
        done = set(existing["person_id"].astype(int))
    todo = ids - done
    print(f"{name}: {len(ids):,} wanted, {len(todo):,} new")
    if todo:
        new = fetch(todo)
        existing = pd.concat([existing, new], ignore_index=True) if len(existing) else new
        _save_ids(name, done | todo)
    save(existing, name)
    return existing


def main() -> None:
    signings = pd.read_parquet(INTERIM / "signings_scope.parquet")
    ranked = pd.read_parquet(INTERIM / "pipeline_rankings.parquet")
    ids = set(signings.mlbam_id.astype(int)) | set(ranked.mlbam_id.dropna().astype(int))
    incremental("stats_milb", ids, lambda s: fetch_stats(s, "milb"))
    bios = incremental("bios_scope", ids, fetch_bios).drop_duplicates("person_id", keep="last")
    debuted = set(bios.loc[bios.mlb_debut_date.notna(), "person_id"].astype(int))
    incremental("stats_mlb", debuted, lambda s: fetch_stats(s, "mlb"))


if __name__ == "__main__":
    main()
