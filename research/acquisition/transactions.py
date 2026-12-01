"""Download the MLB Stats API transaction log month by month.

The transaction log records "Signed as Free Agent" (SFA) events for international amateur
signings together with the MLBAM person id, signing club and transaction date. It is the
backbone of the signing database. Coverage of minor league signings in early years is
incomplete; the coverage audit (research/analysis/coverage.py) quantifies this.
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

from research.acquisition.http import client
from research.common.config import INTERIM, load_config

BASE = "https://statsapi.mlb.com/api/v1/transactions"


def month_windows(start: date, end: date):
    cur = date(start.year, start.month, 1)
    while cur <= end:
        nxt = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
        yield max(cur, start), min(nxt - timedelta(days=1), end)
        cur = nxt


def _flatten(tx: dict) -> dict:
    person = tx.get("person") or {}
    to_team = tx.get("toTeam") or {}
    from_team = tx.get("fromTeam") or {}
    return {
        "transaction_id": tx.get("id"),
        "person_id": person.get("id"),
        "person_name": person.get("fullName"),
        "date": tx.get("date"),
        "effective_date": tx.get("effectiveDate"),
        "resolution_date": tx.get("resolutionDate"),
        "type_code": tx.get("typeCode"),
        "type_desc": tx.get("typeDesc"),
        "to_team_id": to_team.get("id"),
        "to_team_name": to_team.get("name"),
        "from_team_id": from_team.get("id"),
        "from_team_name": from_team.get("name"),
        "description": tx.get("description"),
    }


def fetch_transactions() -> pd.DataFrame:
    cfg = load_config()["acquisition"]
    start = date.fromisoformat(cfg["transactions_start"])
    end = date.fromisoformat(cfg["transactions_end"])
    today = date.today()
    http = client()
    rows: list[dict] = []
    for lo, hi in month_windows(start, end):
        url = f"{BASE}?startDate={lo.isoformat()}&endDate={hi.isoformat()}"
        # Recent months can still receive late-recorded transactions; refresh them weekly.
        max_age = 7 if (today - hi).days < 60 else None
        resp = http.get(url, max_age_days=max_age)
        payload = resp.json()
        for tx in payload.get("transactions", []):
            row = _flatten(tx)
            row["retrieved_at"] = resp.retrieved_at
            rows.append(row)
    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["transaction_id"]).reset_index(drop=True)
    for col in ("person_id", "to_team_id", "from_team_id", "transaction_id"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    out = INTERIM / "transactions_all.parquet"
    df.to_parquet(out, index=False)
    print(f"transactions: {len(df):,} rows; network={http.network_requests} cache={http.cache_hits} -> {out}")
    return df


if __name__ == "__main__":
    fetch_transactions()
