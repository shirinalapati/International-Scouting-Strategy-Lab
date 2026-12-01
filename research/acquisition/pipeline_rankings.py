"""Download MLB Pipeline international prospect rankings (Top 30 / Top 50) by signing year.

Each list page embeds a JSON application state that contains, for every ranked prospect, the
rank, MLBAM person id, position, a "signed" note (date and club) and scouting bios. The
rank is assigned before the signing period opens, so it is signing-time information.
Reported bonuses are not a structured field; they are taken from MLB.com signing-day articles
(see signing_articles.py) and, where those are unavailable, from the list-year bio text.
"""

from __future__ import annotations

import html
import json
import re

import pandas as pd

from research.acquisition.http import client
from research.common.config import INTERIM, load_config

LIST_URL = "https://www.mlb.com/milb/prospects/{year}/international/"


def _find_root_states(obj, out: list[dict]) -> None:
    if isinstance(obj, dict):
        if "ROOT_QUERY" in obj:
            out.append(obj)
            return
        for v in obj.values():
            _find_root_states(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _find_root_states(v, out)


def extract_states(page: str) -> list[dict]:
    """Return every embedded application-state object on the page.

    The list pages carry their server-rendered state in ``<span data-init-state="...">``
    attributes (HTML-escaped JSON). Some pages embed several such blocks.
    """
    states: list[dict] = []
    for m in re.finditer(r'data-init-state="([^"]*)"', page):
        try:
            obj = json.loads(html.unescape(m.group(1)))
        except json.JSONDecodeError:
            continue
        _find_root_states(obj, states)
    return states


def extract_state(page: str, year: int | None = None) -> dict | None:
    """Return the state object that holds the ranking for ``year`` (or the first state)."""
    states = extract_states(page)
    if year is not None:
        for st in states:
            root = st.get("ROOT_QUERY", {})
            if any(f"sel-pr-{year}-international" in k and root[k] for k in root):
                return st
    return states[0] if states else None


def parse_rankings(year: int, page: str, url: str, retrieved_at: str) -> list[dict]:
    state = extract_state(page, year)
    if not state:
        return []
    root = state.get("ROOT_QUERY", {})
    keys = [k for k in root if k.startswith("getPlayerRankingsFromSelection") and f"sel-pr-{year}-international" in k]
    rows: list[dict] = []
    for key in keys:
        for entry in root[key] or []:
            ent = entry.get("playerEntity") or {}
            ref = (ent.get("player") or {}).get("__ref", "")
            person = state.get(ref, {}) if ref else {}
            bios = [
                {"year": b.get("contentTitle"), "text": b.get("contentText")}
                for b in (ent.get("prospectBio") or [])
                if b
            ]
            rows.append(
                {
                    "list_year": year,
                    "rank": entry.get("rank"),
                    "mlbam_id": person.get("id") or (int(ref.split(":")[1]) if ref.startswith("Person:") else None),
                    "first_name": person.get("useName"),
                    "last_name": person.get("useLastName"),
                    "name_slug": person.get("nameSlug"),
                    "birth_country": person.get("birthCountry"),
                    "birth_date": person.get("birthDate"),
                    "position": ent.get("position"),
                    "signed_note": ent.get("signed"),
                    "eta": ent.get("eta"),
                    "bios_json": json.dumps(bios, ensure_ascii=False),
                    "source_url": url,
                    "retrieved_at": retrieved_at,
                    "list_size": len(root[key] or []),
                }
            )
    return rows


def fetch_rankings() -> pd.DataFrame:
    cfg = load_config()["acquisition"]
    http = client()
    rows: list[dict] = []
    for year in range(cfg["rankings_first_year"], cfg["rankings_last_year"] + 1):
        url = LIST_URL.format(year=year)
        try:
            resp = http.get(url)
        except Exception as exc:  # a missing year is not fatal
            print(f"  {year}: request failed ({exc})")
            continue
        parsed = parse_rankings(year, resp.text, url, resp.retrieved_at)
        print(f"  {year}: {len(parsed)} ranked prospects")
        rows.extend(parsed)
    df = pd.DataFrame(rows)
    out = INTERIM / "pipeline_rankings.parquet"
    df.to_parquet(out, index=False)
    print(f"rankings: {len(df)} rows -> {out}")
    return df


if __name__ == "__main__":
    fetch_rankings()
