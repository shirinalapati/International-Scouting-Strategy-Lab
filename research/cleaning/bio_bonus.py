"""Extract a reported signing bonus from an MLB Pipeline scouting bio.

Used only for list years without a structured signing tracker (2012-2013) and as an
independent check on the tracker values. The extractor is deliberately conservative: it
returns a value only when every bonus-like amount it finds agrees, and it ignores sentences
about pools, totals, taxes or club-wide spending.

Validation against tracker values is reported in reports/data_quality_report.md.
"""

from __future__ import annotations

import html
import json
import re

from research.cleaning.normalize import normalize_name

EXCLUDE = re.compile(
    r"\b(pool|pools|outlay|spent|spend|spending|overage|tax|penalt\w*|combined|total|allotment|budget|"
    r"salar\w*|contract worth|guaranteed|million in bonuses|bonuses)\b",
    re.IGNORECASE,
)
AMT = r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(million)?"
VERB = re.compile(
    r"\b(sign\w*|ink\w*|land\w*|agree\w*|gave|giv\w*|paid|pay\w*|earn\w*|command\w*|got|land)\b[^$.]{0,90}?" + AMT,
    re.IGNORECASE,
)
BONUS_AFTER = re.compile(AMT + r"\s+(?:signing\s+)?bonus", re.IGNORECASE)


def _to_usd(num: str, million: str | None) -> float:
    v = float(num.replace(",", ""))
    return v * 1_000_000 if million else v


def list_year_bio(bios_json: str, list_year: int) -> str:
    bios = json.loads(bios_json or "[]")
    same = [b for b in bios if str(b.get("year")) == str(list_year)]
    if same:
        return same[0].get("text") or ""
    dated = sorted((b for b in bios if b.get("text")), key=lambda b: str(b.get("year")))
    return dated[0]["text"] if dated else ""


def extract_bonus(text: str, first_name: str | None, last_name: str | None) -> tuple[float | None, str]:
    """Return (amount, status). Status explains acceptance or the reason for rejection."""
    if not text:
        return None, "no bio"
    clean = re.sub(r"<[^>]+>", " ", html.unescape(text)).replace("\xa0", " ")
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", clean)
    last = normalize_name(last_name).split()[-1] if last_name else ""
    candidates: list[float] = []
    for s in sentences:
        if "$" not in s:
            continue
        # Parenthetical amount immediately after the player's surname: "Torres ($1.7 million)".
        if last:
            for m in re.finditer(r"([A-Za-zÀ-ÿ'\-]+)\s*\(" + AMT + r"\)", s):
                if normalize_name(m.group(1)) == last:
                    candidates.append(_to_usd(m.group(2), m.group(3)))
        if EXCLUDE.search(s):
            continue
        for rx in (VERB, BONUS_AFTER):
            for m in rx.finditer(s):
                groups = m.groups()
                num, mil = groups[-2], groups[-1]
                candidates.append(_to_usd(num, mil))
    candidates = [c for c in candidates if 10_000 <= c <= 30_000_000]
    if not candidates:
        return None, "no bonus statement"
    distinct = sorted(set(round(c, -3) for c in candidates))
    if len(distinct) > 1:
        return None, "conflicting amounts in bio"
    return float(distinct[0]), "extracted"
