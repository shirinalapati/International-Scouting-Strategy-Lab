"""Write config/bonus_pools.csv: initial international bonus pools by organization and period.

Transcribed from the pool tables published in the MLB.com articles listed below. These are
*initial* pools: they do not reflect pool money traded during the period, so they are not the
final amount each club could spend. Validation: every period must list exactly 30 clubs.
"""

from __future__ import annotations

import csv

from research.common.config import ROOT
from research.common.teams import ORGS, org_from_abbreviation, org_from_nickname

CITY = {
    "cincinnati": 113, "detroit": 116, "miami": 146, "milwaukee": 158, "minnesota": 142, "tampa bay": 139,
    "arizona": 109, "baltimore": 110, "cleveland": 114, "colorado": 115, "kansas city": 118, "pittsburgh": 134,
    "san diego": 135, "st. louis": 138, "boston": 111, "chicago cubs": 112, "chicago white sox": 145,
    "houston": 117, "los angeles dodgers": 119, "new york mets": 121, "oakland": 133, "seattle": 136,
    "san francisco": 137, "texas": 140, "toronto": 141, "washington": 120, "los angeles angels": 108,
    "philadelphia": 143, "new york yankees": 147, "atlanta": 144,
}

SOURCES = {
    2018: "https://www.mlb.com/news/international-signing-bonus-pools-for-2018-19-c303722864",
    2019: "https://www.mlb.com/news/international-prospect-signings-july-2-2019",
    2021: "https://www.mlb.com/news/mlb-international-signing-day-2020-21",
    2022: "https://www.mlb.com/news/mlb-international-prospects-signing-day-2021-22",
    2023: "https://www.mlb.com/news/mlb-international-prospects-signing-day-2023",
    2024: "https://www.mlb.com/news/mlb-international-prospects-signing-day-2024",
    2025: "https://www.mlb.com/news/mlb-international-prospects-signing-day-2025",
    2026: "https://www.mlb.com/news/mlb-international-prospects-signing-day-2026",
}

TIERS = {
    2018: [
        (6025400, "Reds, Marlins, Brewers, Twins, Athletics, Rays"),
        (5504500, "D-backs, Orioles, Indians, Rockies, Royals, Pirates, Padres"),
        (5004500, "Cardinals"),
        (4983500, "Braves, Red Sox, Cubs, White Sox, Tigers, Astros, Angels, Dodgers, Yankees, Mets, Mariners, Giants, Rangers, Blue Jays, Nationals"),
        (3949000, "Phillies"),
    ],
    2019: [
        (6481200, "D-backs, Orioles, Indians, Rockies, Royals, Pirates, Padres, Cardinals"),
        (5939800, "Reds, Marlins, Brewers, Twins, A's, Rays"),
        (5398300, "Red Sox, Cubs, White Sox, Tigers, Astros, Angels, Mets, Yankees, Giants, Mariners, Rangers, Blue Jays"),
        (4821400, "Dodgers, Phillies"),
        (4321400, "Nationals"),
        (0, "Braves"),
    ],
    2021: [
        (6431000, "Cincinnati, Detroit, Miami, Milwaukee, Minnesota, Tampa Bay"),
        (5889600, "Arizona, Baltimore, Cleveland, Colorado, Kansas City, Pittsburgh, San Diego, St. Louis"),
        (5348100, "Boston, Chicago Cubs, Chicago White Sox, Houston, Los Angeles Dodgers, New York Mets, Oakland, Seattle, San Francisco, Texas, Toronto, Washington"),
        (4732700, "Los Angeles Angels, Philadelphia"),
        (4232700, "New York Yankees"),
        (1572000, "Atlanta"),
    ],
    2022: [
        (6262600, "Cardinals, D-backs, Indians, Orioles, Padres, Pirates, Rockies, Royals"),
        (5721500, "Brewers, Marlins, Rays, Reds, Tigers, Twins"),
        (5179700, "Angels, Astros, Athletics, Braves, Cubs, Giants, Mariners, Mets, Nationals, Phillies, Rangers, Red Sox, White Sox, Yankees"),
        (4644000, "Dodgers, Blue Jays"),
    ],
    2023: [
        (6366900, "Athletics, Brewers, Mariners, Marlins, Rays, Reds, Tigers, Twins"),
        (5825500, "D-backs, Guardians, Orioles, Padres, Pirates, Rockies, Royals"),
        (5284000, "Astros, Blue Jays, Braves, Cardinals, Cubs, Giants, Mets, Nationals, White Sox, Yankees"),
        (4644000, "Angels, Phillies, Red Sox"),
        (4144000, "Dodgers, Rangers"),
    ],
    # 2024: two tiers were published rounded ("$6.52 million", "$5.284 million", "$5.152 million").
    2024: [
        (7114800, "D-backs, Guardians, Orioles, Pirates, Rockies, Royals"),
        (6520000, "Athletics, Brewers, Mariners, Marlins, Rays, Reds, Tigers, Twins"),
        (5284000, "Astros, Braves, Dodgers, Giants, Mets, Nationals, Red Sox, White Sox"),
        (5152000, "Angels, Blue Jays, Cardinals, Cubs"),
        (4652200, "Rangers, Padres, Phillies, Yankees"),
    ],
    2025: [
        (7555500, "ATH, CIN, DET, MIA, MIL, MIN, SEA, TB"),
        (6908600, "ARI, BAL, CLE, COL, KC, PIT"),
        (6261600, "ATL, BOS, CHC, CWS, LAA, NYM, NYY, PHI, SD, TEX, TOR, WSH"),
        (5646200, "HOU, STL"),
        (5146200, "LAD, SF"),
    ],
    2026: [
        (8034900, "AZ, BAL, CLE, COL, KC, PIT, STL"),
        (7357100, "ATH, CIN, DET, MIA, MIL, MIN, SEA, TB"),
        (6679200, "ATL, CHC, CWS, LAA, LAD, PHI, TEX, WSH"),
        (5940000, "BOS, SD, TOR"),
        (5440000, "HOU, NYY, NYM, SF"),
    ],
}

NOTES = {
    2018: "Hard-cap era (2017 CBA). Phillies and Cardinals pools reduced after qualifying-offer signings.",
    2019: "Braves had no pool (penalty for signing violations).",
    2021: "Pool money could not be traded in the 2020-21 period. Braves pool reduced (penalty).",
    2022: "Pool money could not be traded in the 2021-22 period.",
    2023: "Forfeited money redistributed to other clubs (per MLB.com).",
    2024: "Two tiers published rounded to the nearest $1,000.",
    2025: "",
    2026: "",
}


def org_id(token: str) -> int:
    t = token.strip()
    for f in (org_from_abbreviation, org_from_nickname, lambda x: CITY.get(x.lower())):
        oid = f(t)
        if oid:
            return oid
    raise ValueError(f"unknown club: {token}")


def main() -> None:
    rows = []
    for year, tiers in TIERS.items():
        ids = []
        for amount, clubs in tiers:
            for c in clubs.split(","):
                oid = org_id(c)
                ids.append(oid)
                rows.append({
                    "period_open_year": year, "org_id": oid, "org_abbreviation": ORGS[oid][1],
                    "initial_pool_usd": amount, "source_url": SOURCES[year], "note": NOTES[year],
                })
        assert len(ids) == 30 and len(set(ids)) == 30, f"{year}: {len(ids)} entries, {len(set(ids))} unique"
    out = ROOT / "config" / "bonus_pools.csv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows -> {out}")


if __name__ == "__main__":
    main()
