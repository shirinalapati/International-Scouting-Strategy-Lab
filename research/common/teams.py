"""MLB organization identifiers and the name variants used by different sources."""

from __future__ import annotations

ORGS = {
    108: ("Los Angeles Angels", "LAA"),
    109: ("Arizona Diamondbacks", "AZ"),
    110: ("Baltimore Orioles", "BAL"),
    111: ("Boston Red Sox", "BOS"),
    112: ("Chicago Cubs", "CHC"),
    113: ("Cincinnati Reds", "CIN"),
    114: ("Cleveland Guardians", "CLE"),
    115: ("Colorado Rockies", "COL"),
    116: ("Detroit Tigers", "DET"),
    117: ("Houston Astros", "HOU"),
    118: ("Kansas City Royals", "KC"),
    119: ("Los Angeles Dodgers", "LAD"),
    120: ("Washington Nationals", "WSH"),
    121: ("New York Mets", "NYM"),
    133: ("Athletics", "ATH"),
    134: ("Pittsburgh Pirates", "PIT"),
    135: ("San Diego Padres", "SD"),
    136: ("Seattle Mariners", "SEA"),
    137: ("San Francisco Giants", "SF"),
    138: ("St. Louis Cardinals", "STL"),
    139: ("Tampa Bay Rays", "TB"),
    140: ("Texas Rangers", "TEX"),
    141: ("Toronto Blue Jays", "TOR"),
    142: ("Minnesota Twins", "MIN"),
    143: ("Philadelphia Phillies", "PHI"),
    144: ("Atlanta Braves", "ATL"),
    145: ("Chicago White Sox", "CWS"),
    146: ("Miami Marlins", "MIA"),
    147: ("New York Yankees", "NYY"),
    158: ("Milwaukee Brewers", "MIL"),
}

NICKNAMES = {
    "angels": 108, "d-backs": 109, "diamondbacks": 109, "dbacks": 109, "orioles": 110,
    "red sox": 111, "cubs": 112, "reds": 113, "indians": 114, "guardians": 114, "rockies": 115,
    "tigers": 116, "astros": 117, "royals": 118, "dodgers": 119, "nationals": 120, "mets": 121,
    "athletics": 133, "a's": 133, "as": 133, "pirates": 134, "padres": 135, "mariners": 136,
    "giants": 137, "cardinals": 138, "rays": 139, "rangers": 140, "blue jays": 141, "twins": 142,
    "phillies": 143, "braves": 144, "white sox": 145, "marlins": 146, "yankees": 147, "brewers": 158,
}

ABBREVIATIONS = {
    "LAA": 108, "ANA": 108, "ARI": 109, "AZ": 109, "BAL": 110, "BOS": 111, "CHC": 112, "CIN": 113,
    "CLE": 114, "COL": 115, "DET": 116, "HOU": 117, "KC": 118, "KCR": 118, "LAD": 119, "WSH": 120,
    "WSN": 120, "WAS": 120, "NYM": 121, "OAK": 133, "ATH": 133, "PIT": 134, "SD": 135, "SDP": 135,
    "SEA": 136, "SF": 137, "SFG": 137, "STL": 138, "TB": 139, "TBR": 139, "TEX": 140, "TOR": 141,
    "MIN": 142, "PHI": 143, "ATL": 144, "CWS": 145, "CHW": 145, "MIA": 146, "FLA": 146, "NYY": 147,
    "MIL": 158,
}


def org_from_nickname(name: str | None) -> int | None:
    if not name:
        return None
    key = name.strip().lower().replace(".", "")
    return NICKNAMES.get(key)


def org_from_abbreviation(abbr: str | None) -> int | None:
    if not abbr:
        return None
    return ABBREVIATIONS.get(abbr.strip().upper())


def org_name(org_id: int | None) -> str | None:
    return ORGS.get(int(org_id), (None,))[0] if org_id is not None else None


def org_abbreviation(org_id: int | None) -> str | None:
    return ORGS.get(int(org_id), (None, None))[1] if org_id is not None else None
