"""Read dates written in English or French."""

import re
from datetime import date

import dateparser

# A misread year such as 2824 must not pass for a real one.
YEARS = range(1990, 2100)

_TIME = r"(?:[ T]+[0-9]{1,2}[:h][0-9]{2}(?::[0-9]{2})?)?"
_YEAR_FIRST = re.compile(rf"([0-9]{{4}})([-/.])([0-9]{{1,2}})\2([0-9]{{1,2}}){_TIME}")
_YEAR_LAST = re.compile(rf"([0-9]{{1,2}})([-/.])([0-9]{{1,2}})\2([0-9]{{4}}|[0-9]{{2}}){_TIME}")

# "22 mai 2024" and "May 22, 2024", with letters only in the month. A digit there is a misread
# letter, and dateparser would guess around it.
_LETTERS = r"[^\W\d_]+\.?"
_WITH_MONTH_NAME = re.compile(
    rf"(?:{_LETTERS},?\s+)?"  # a weekday, or "le" in French
    rf"(?:[0-9]{{1,2}}(?:st|nd|rd|th|er)?[\s-]+{_LETTERS}|{_LETTERS}\s+[0-9]{{1,2}}(?:st|nd|rd|th)?)"
    rf",?[\s-]+(?:[0-9]{{4}}|[0-9]{{2}})",
    re.IGNORECASE,
)


def parse_date(text: str, day_first: bool = True) -> date | None:
    """Read a full date. day_first decides "03/04/2024": 3 April if true, 4 March if false."""
    text = text.strip()
    if match := _YEAR_FIRST.fullmatch(text):
        return _date(int(match[1]), int(match[3]), int(match[4]))

    if match := _YEAR_LAST.fullmatch(text):
        first, second, year = int(match[1]), int(match[3]), _full_year(match[4])
        day, month = (first, second) if day_first else (second, first)
        # "05/22/2024" has only one possible reading, because there is no month 22.
        return _date(year, month, day) or _date(year, day, month)

    if _WITH_MONTH_NAME.fullmatch(text):
        found = dateparser.parse(
            text,
            languages=["en", "fr"],
            # The day, the month and the year must all be there.
            settings={"STRICT_PARSING": True, "PARSERS": ["absolute-time"]},
        )
        return _date(found.year, found.month, found.day) if found else None

    return None


def _full_year(text: str) -> int:
    year = int(text)
    if len(text) == 4:
        return year
    return year + (1900 if year >= 90 else 2000)


def _date(year: int, month: int, day: int) -> date | None:
    if year not in YEARS:
        return None
    try:
        return date(year, month, day)
    except ValueError:  # for example 31 February
        return None
