"""International signing periods and development-season arithmetic.

Signing-period history (verified against MLB.com coverage; see reports/research_report.md):

* Through 2018-19 the period opened on July 2 and closed the following June 15.
* The 2019-20 period opened July 2, 2019. Because of the pandemic, the period scheduled to open
  July 2, 2020 instead opened January 15, 2021 and closed December 15, 2021 (MLB calls it the
  2020-21 period; MLB.com, Jan. 15, 2021). No period opened in calendar 2020, so signings
  recorded between June 16, 2020 and January 14, 2021 are assigned to the 2019-20 period.
* From January 15, 2021 onward, periods open January 15 and close December 15.
  MLB.com labels them 2020-21 (opened Jan 2021), 2021-22 (opened Jan 2022), then 2023, 2024,
  2025 and 2026.

Signings recorded during a closed window (e.g. June 16 - July 1) are assigned to the period
that just closed, because the transaction date in that window reflects late recording.

Development seasons: a player's first playable season is the next affiliated season he could
appear in after signing (July signings: the following year; January signings: the same year).
The 2020 minor league season was cancelled and is not counted as a development season.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from research.common.config import load_config


@dataclass(frozen=True)
class Period:
    open_year: int      # calendar year in which the period opened
    label: str          # MLB-style label
    start: date
    era: str            # "July 2" or "January 15"


def signing_period(d: date) -> Period:
    if date(2020, 6, 16) <= d < date(2021, 1, 15):
        return Period(2019, "2019-20", date(2019, 7, 2), "July 2")
    if d < date(2021, 1, 15):
        y = d.year if d >= date(d.year, 7, 2) else d.year - 1
        label = f"{y}-{str(y + 1)[-2:]}"
        return Period(y, label, date(y, 7, 2), "July 2")
    y = d.year if d >= date(d.year, 1, 15) else d.year - 1
    if y == 2021:
        label = "2020-21"
    elif y == 2022:
        label = "2021-22"
    else:
        label = str(y)
    return Period(y, label, date(y, 1, 15), "January 15")


def cancelled_seasons() -> set[int]:
    return set(load_config()["outcomes"]["cancelled_seasons"])


def first_calendar_season(d: date) -> int:
    """First season after signing, counting calendar seasons (a cancelled season still counts).

    July-era signings made from July onward start the following year (the Dominican Summer
    League season is already half over on July 2). Signings made from September onward also
    roll to the next year because the summer leagues have finished.
    """
    if signing_period(d).era == "July 2" and d >= date(d.year, 7, 2):
        return d.year + 1
    if d.month >= 9:
        return d.year + 1
    return d.year


def first_playable_season(d: date) -> int:
    """First affiliated season a player could actually play in (cancelled seasons skipped).

    Two conventions are reported for follow-up windows that span 2020:
    * playable seasons (primary): 2020 is skipped, so every player gets the same number of
      seasons with games, but players whose window spans 2020 are a year older at its end;
    * calendar seasons (alternative): 2020 counts, so ages match but those players had one
      fewer season with games.
    Neither is neutral; results that depend on the choice are reported under both.
    """
    season = first_calendar_season(d)
    while season in cancelled_seasons():
        season += 1
    return season


def nth_playable_season(first_season: int, n: int) -> int:
    """Calendar season that is the n-th playable development season (n=1 is ``first_season``)."""
    skip = cancelled_seasons()
    season, count = first_season, 0
    while True:
        if season not in skip:
            count += 1
            if count == n:
                return season
        season += 1


def playable_seasons_between(first_season: int, last_season: int) -> int:
    """Number of playable seasons from ``first_season`` through ``last_season`` inclusive."""
    if last_season < first_season:
        return 0
    skip = cancelled_seasons()
    return sum(1 for s in range(first_season, last_season + 1) if s not in skip)
