"""Reported signing bonuses for ranked international prospects from MLB.com signing-day trackers.

Each tracker lists MLB Pipeline's ranked international prospects (Top 30 or Top 50) for the
period with the agreeing club and the reported bonus. Formats differ by year, so entries are
parsed into (rank, name, position, country, club, amount, markers) and then linked to the
ranked list by list year and rank, with a name check (research/matching/identity.py).

Bonus figures in these trackers are reported, not audited; MLB.com notes that most are not
confirmed by clubs. Markers such as "*" or "+" (club confirmed) and bold type are kept as raw
flags. Source precedence for conflicting reports is documented in research/cleaning/bonuses.py.
"""

from __future__ import annotations

import html
import json
import re

import pandas as pd

from research.acquisition.http import client
from research.common.config import INTERIM

# list_year -> tracker URLs (in order of publication). Verified accessible without login.
ARTICLES: dict[int, list[str]] = {
    2014: ["https://www.mlb.com/news/clubs-agree-to-terms-with-top-international-prospects/c-82709266"],
    2015: ["https://www.mlb.com/news/clubs-sign-top-july-2-international-prospects/c-134058394"],
    2016: ["https://www.mlb.com/news/top-international-prospects-signing-on-july-2-c187260304"],
    2017: ["https://www.mlb.com/news/top-international-prospects-sign-on-july-2-c239881502"],
    2018: [
        "https://www.mlb.com/news/july-2-international-prospects-signing-tracker-c283495622",
        "https://www.mlb.com/news/international-signing-bonus-pools-for-2018-19-c303722864",
    ],
    2019: ["https://www.mlb.com/news/international-prospect-signings-july-2-2019"],
    2021: ["https://www.mlb.com/news/mlb-international-signing-day-2020-21"],
    2022: ["https://www.mlb.com/news/mlb-international-prospects-signing-day-2021-22"],
    2023: ["https://www.mlb.com/news/mlb-international-prospects-signing-day-2023"],
    2024: ["https://www.mlb.com/news/mlb-international-prospects-signing-day-2024"],
    2025: ["https://www.mlb.com/news/mlb-international-prospects-signing-day-2025"],
    2026: ["https://www.mlb.com/news/mlb-international-prospects-signing-day-2026"],
}

ENTRY_RE = re.compile(r"^\s*(\d{1,2})\s*(?:\\\.|\.|\))\s+(.+?)\s*$")
BULLET_RE = re.compile(r"^\s*[•·]\s+(.+?)\s*$")
AMOUNT_RE = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(million|M\b|K\b)?", re.IGNORECASE)
# 2018 tracker occasionally omits the dollar sign: "(2,750,000)".
BARE_AMOUNT_RE = re.compile(r"\((\d{1,2},\d{3},\d{3}|\d{3},\d{3})\)")
ID_RE = re.compile(r"/international/[a-z0-9\-]+-(\d{6})")


def _published(page: str) -> str | None:
    for pat in (r'"datePublished"\s*:\s*"([^"]+)"', r'"contentDate"\s*:\s*"([^"]+)"'):
        m = re.search(pat, page)
        if m:
            return m.group(1)
    m = re.search(r"ymd=(20\d{6})", page)  # legacy articles: date of the linked club stories
    if m:
        d = m.group(1)
        return f"{d[:4]}-{d[4:6]}-{d[6:]} (approx., from linked stories)"
    return None


def _content_lines(page: str) -> list[str]:
    """Return candidate text lines (keeping a raw copy with markup for marker detection)."""
    chunks = []
    for b in re.findall(r'"content":"((?:[^"\\]|\\.)*)"', page):
        try:
            chunks.append(json.loads('"' + b + '"'))
        except json.JSONDecodeError:
            continue
    body = "\n".join(chunks) if any("$" in c for c in chunks) else page
    body = re.sub(r"<br\s*/?>|</p>|</li>|<p>", "\n", body)
    return [ln for ln in body.split("\n") if ln.strip()]


def _strip(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = s.replace("**", "").replace("\\.", ".")
    s = re.sub(r"\[More »\]\([^)]*\)", "", s)
    s = s.replace("More »", "").replace("#", "")
    return re.sub(r"\s+", " ", s).strip()


def parse_entry(raw_line: str) -> dict | None:
    m_id = ID_RE.search(raw_line)
    text = _strip(raw_line)
    m = ENTRY_RE.match(text)
    if m:
        rank, rest = int(m.group(1)), m.group(2)
    else:
        mb = BULLET_RE.match(text)
        if not mb:
            return None
        rank, rest = None, mb.group(1)  # unranked bullet list (matched by name later)
    if rest.count(",") < 2:
        return None
    # Documented correction: one tracker prints "$1,100.000" for $1,100,000. A period followed by
    # exactly three digits after a comma group is a thousands separator typo. The original text is
    # retained in ``amount_text_original``.
    original_rest = rest
    rest = re.sub(r"(\d),(\d{3})\.(\d{3})\b", r"\1,\2,\3", rest)
    typo_corrected = rest != original_rest
    amt = AMOUNT_RE.search(rest) or BARE_AMOUNT_RE.search(rest)
    amount = None
    if amt:
        val = float(amt.group(1).replace(",", ""))
        unit = (amt.group(2) or "").lower() if amt.re is AMOUNT_RE else ""
        amount = val * 1_000_000 if unit in {"million", "m"} else val * 1_000 if unit == "k" else val
        if amount < 1000:  # e.g. "$4.2" without "million" would be malformed
            amount = None
        rest_wo = (rest[: amt.start()] + rest[amt.end():])
    else:
        rest_wo = rest
    rest_wo = re.sub(r"\(\s*\)", "", rest_wo).strip(" :")
    parts = [p.strip() for p in rest_wo.split(",")]
    name, pos = parts[0], parts[1]
    tail = ", ".join(parts[2:])
    country, club = tail, None
    for sep in (" --- ", " -- ", " – ", " — ", " - ", ": ", ", "):
        if sep in tail:
            country, club = tail.split(sep, 1)
            break
    else:
        if tail.endswith(":"):
            country = tail[:-1]
    club = (club or "").strip(" :")
    raw_club = club
    markers = "".join(ch for ch in (name + club) if ch in "*+")
    name = name.replace("*", "").replace("+", "").strip()
    club = club.replace("*", "").replace("+", "").strip()
    club = re.sub(r"\s*\(.*$", "", club).strip()
    if club.upper() in {"TBA", "TBD", "UNSIGNED", ""}:
        club = None
    amount_bold = bool(amt) and bool(re.search(r"\*\*\s*\$", raw_line) or re.search(r"<b>\s*\(?\$", raw_line))
    return {
        "rank": rank,
        "name": name,
        "position": pos,
        "country_raw": country.strip(" :"),
        "club_raw": raw_club,
        "club": club,
        "amount_usd": amount,
        "amount_text": amt.group(0) if amt else None,
        "amount_text_original": original_rest if typo_corrected else None,
        "amount_typo_corrected": typo_corrected,
        "markers": markers or None,
        "amount_bold": amount_bold,
        "linked_mlbam_id": int(m_id.group(1)) if m_id else None,
    }


def fetch_articles() -> pd.DataFrame:
    http = client()
    rows = []
    for list_year, urls in ARTICLES.items():
        for order, url in enumerate(urls):
            resp = http.get(url)
            pub = _published(resp.text)
            seen = set()
            for ln in _content_lines(resp.text):
                e = parse_entry(ln)
                if not e:
                    continue
                key = e["rank"] if e["rank"] is not None else e["name"]
                if key in seen:
                    continue
                seen.add(key)
                e.update(
                    {
                        "list_year": list_year,
                        "source_url": url,
                        "source_order": order,
                        "source_published": pub,
                        "retrieved_at": resp.retrieved_at,
                    }
                )
                rows.append(e)
            print(f"  {list_year} [{order}] {len(seen)} entries  published={pub}")
    df = pd.DataFrame(rows)
    out = INTERIM / "bonus_reports_articles.parquet"
    df.to_parquet(out, index=False)
    print(f"article bonus reports: {len(df)} rows -> {out}")
    return df


if __name__ == "__main__":
    fetch_articles()


# ---------------------------------------------------------------------------------------------
# "$300,000 or more" lists (2018-19 onward): every other reported signing at or above $300,000,
# grouped under club headings. These extend bonus coverage beyond the ranked Top 30/50.
# ---------------------------------------------------------------------------------------------

THRESHOLD_HEADER = re.compile(r"\$300,000 or more", re.IGNORECASE)
THRESHOLD_ENTRY = re.compile(r"^(?P<body>.+?)\s+--\s+(?P<amount>\$\s?[\d,\.]+(?:\s*million)?)\s*$", re.IGNORECASE)


def _parse_amount_strict(text: str) -> tuple[float | None, bool]:
    """Parse '$650,000' or '$1.7 million'. Returns (amount, malformed)."""
    t = text.replace("$", "").strip().lower()
    if "million" in t:
        try:
            return float(t.replace("million", "").strip()) * 1_000_000, False
        except ValueError:
            return None, True
    if not re.fullmatch(r"\d{1,3}(,\d{3})*(\.\d+)?", t):
        return None, True  # e.g. "300,0000": malformed grouping, excluded rather than guessed
    return float(t.replace(",", "")), False


def parse_threshold_list(page: str) -> list[dict]:
    from research.common.teams import org_from_nickname

    lines = [_strip(ln) for ln in _content_lines(page)]
    start = next((i for i, ln in enumerate(lines) if THRESHOLD_HEADER.search(ln)), None)
    if start is None:
        return []
    rows, club = [], None
    for ln in lines[start + 1:]:
        if org_from_nickname(ln) is not None:
            club = ln
            continue
        m = THRESHOLD_ENTRY.match(ln)
        if not m:
            continue
        amount, malformed = _parse_amount_strict(m.group("amount"))
        parts = [p.strip() for p in m.group("body").split(",")]
        if len(parts) >= 3:
            name, pos, country = parts[0], parts[1], ", ".join(parts[2:])
        elif len(parts) == 2:
            name, pos, country = parts[0], None, parts[1]
        else:
            continue
        rows.append({"club": club, "name": name, "position": pos, "country_raw": country,
                     "amount_usd": amount, "amount_text": m.group("amount"), "amount_malformed": malformed})
    return rows


def fetch_threshold_lists() -> pd.DataFrame:
    http = client()
    rows = []
    for list_year, urls in ARTICLES.items():
        for order, url in enumerate(urls):
            resp = http.get(url)
            parsed = parse_threshold_list(resp.text)
            for r in parsed:
                r.update({"list_year": list_year, "source_url": url, "source_published": _published(resp.text),
                          "retrieved_at": resp.retrieved_at})
            rows.extend(parsed)
            if parsed:
                print(f"  {list_year}: {len(parsed)} signings at $300,000+ outside the ranked list")
    df = pd.DataFrame(rows)
    df.to_parquet(INTERIM / "bonus_reports_threshold.parquet", index=False)
    return df
