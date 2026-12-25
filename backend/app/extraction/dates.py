"""Read dates written in English or French."""

import re
from datetime import date

import dateparser


def parse_date(text: str, day_first: bool = True) -> date | None:
    """Read a full date. day_first decides "03/04/2024": 3 April if true, 4 March if false."""
    order = "DMY" if day_first else "MDY"
    if re.match(r"\s*[0-9]{4}\b", text):
        order = "YMD"

    found = dateparser.parse(
        text,
        languages=["en", "fr"],
        settings={
            "DATE_ORDER": order,
            "STRICT_PARSING": True,  # the day, the month and the year must all be there
            "PARSERS": ["absolute-time"],  # leaves out "yesterday" and "30 days"
        },
    )
    return found.date() if found else None
