"""Normalization helpers for countries, markets and player names.

Original values are always retained next to the normalized ones; these helpers never discard
source information.
"""

from __future__ import annotations

import re
import unicodedata

# MLB Stats API birth-country values mix full names and three-letter codes.
COUNTRY_ALIASES = {
    "DOM": "Dominican Republic",
    "D.R.": "Dominican Republic",
    "D.R": "Dominican Republic",
    "DR": "Dominican Republic",
    "VEN": "Venezuela",
    "Ven.": "Venezuela",
    "Ven": "Venezuela",
    "Cur.": "Curacao",
    "Col.": "Colombia",
    "Pan.": "Panama",
    "Mex.": "Mexico",
    "Nic.": "Nicaragua",
    "Bah.": "Bahamas",
    "Bra.": "Brazil",
    "CUB": "Cuba",
    "CUW": "Curacao",
    "Curaçao": "Curacao",
    "COL": "Colombia",
    "MEX": "Mexico",
    "PAN": "Panama",
    "NCA": "Nicaragua",
    "BAH": "Bahamas",
    "The Bahamas": "Bahamas",
    "CAN": "Canada",
    "PUR": "Puerto Rico",
    "JPN": "Japan",
    "ESP": "Spain",
    "HKG": "Hong Kong",
    "RU1": "Russia",
    "KOR": "South Korea",
    "Republic of Korea": "South Korea",
    "Korea": "South Korea",
    "TPE": "Taiwan",
    "AUS": "Australia",
    "United States of America": "USA",
    "United States": "USA",
    "Czechoslovakia": "Czechia",
    "Czech Republic": "Czechia",
    "England": "United Kingdom",
    "Great Britain": "United Kingdom",
    "Holland": "Netherlands",
}

# Analysis markets. Individual countries with enough reported signings are shown on their own;
# smaller countries are pooled into regional groups so that no estimate rests on a handful of
# players. The grouping is fixed in advance and does not depend on outcomes.
PRIMARY_MARKETS = [
    "Dominican Republic",
    "Venezuela",
    "Cuba",
    "Mexico",
    "Colombia",
    "Panama",
    "Nicaragua",
]
CARIBBEAN_OTHER = {
    "Curacao", "Aruba", "Bahamas", "Sint Maarten", "Saint Martin", "Haiti", "Jamaica",
    "Antigua and Barbuda", "British Virgin Islands", "Bermuda", "Saint Kitts and Nevis",
    "Saint Lucia", "Trinidad and Tobago", "Barbados", "Belize", "Bonaire",
}
LATAM_OTHER = {"Brazil", "Honduras", "Guatemala", "El Salvador", "Costa Rica", "Ecuador", "Peru",
               "Argentina", "Chile", "Uruguay", "Paraguay", "Bolivia"}
ASIA_PACIFIC = {"Japan", "South Korea", "Taiwan", "Australia", "China", "Hong Kong", "Philippines",
                "New Zealand", "Indonesia", "Singapore", "Guam", "Thailand", "Vietnam", "India",
                "Pakistan", "Fiji"}


def normalize_country(raw: str | None) -> str | None:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s or s.lower() in {"nan", "none"}:
        return None
    return COUNTRY_ALIASES.get(s, s)


DRAFT_BORN = {"USA", "Puerto Rico", "Canada", "U.S. Virgin Islands", "Guam", "American Samoa",
              "Northern Mariana Islands"}


def market_group(country: str | None) -> str:
    """Map a normalized birth country to the analysis market label (birth-country based)."""
    if country is None:
        return "Unknown"
    if country in PRIMARY_MARKETS:
        return country
    if country in DRAFT_BORN:
        return "Born in U.S./Canada/P.R."
    if country in CARIBBEAN_OTHER:
        return "Other Caribbean"
    if country in LATAM_OTHER:
        return "Other Latin America"
    if country in ASIA_PACIFIC:
        return "Asia-Pacific"
    return "Europe, Africa & other"


SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def normalize_name(name: str | None) -> str:
    """Lower-case ASCII name without punctuation or generational suffixes."""
    if not name:
        return ""
    s = strip_accents(str(name)).lower()
    s = s.replace("-", " ").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z\s]", " ", s)
    tokens = [t for t in s.split() if t and t not in SUFFIXES]
    return " ".join(tokens)


def name_tokens(name: str | None) -> set[str]:
    return set(normalize_name(name).split())


def name_similarity(a: str | None, b: str | None) -> float:
    """Token-based similarity in [0, 1] that tolerates dropped middle or maternal names.

    Hispanic naming conventions mean the same player can appear as "Jose Luis Acevedo",
    "Jose Acevedo" or "Jose Luis Acevedo Perez". The score is the share of the shorter
    name's tokens found in the longer name, with a penalty when the final surname token in the
    shorter name is missing entirely.
    """
    ta, tb = normalize_name(a).split(), normalize_name(b).split()
    if not ta or not tb:
        return 0.0
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    long_set = set(long_)
    hits = sum(1 for t in short if t in long_set)
    score = hits / len(short)
    if short[-1] not in long_set:
        score *= 0.5
    return round(score, 3)
