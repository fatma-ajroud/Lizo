from datetime import date

import pytest

from app.extraction.dates import parse_date


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("22/05/2024", date(2024, 5, 22)),
        ("22.05.2024", date(2024, 5, 22)),
        ("22-05-24", date(2024, 5, 22)),
        ("05/22/2024", date(2024, 5, 22)),  # there is no month 22, so only one reading works
        ("22/05/2024 14:30", date(2024, 5, 22)),
        ("30/12/99", date(1999, 12, 30)),
        # French
        ("1er août 2024", date(2024, 8, 1)),
        ("1ER AOUT 2024", date(2024, 8, 1)),
        ("15 févr. 2024", date(2024, 2, 15)),
        ("mercredi 22 mai 2024", date(2024, 5, 22)),
        ("22\u00a0mai\u00a02024", date(2024, 5, 22)),
        ("Le 22 mai 2024", date(2024, 5, 22)),
        # English
        ("May 22, 2024", date(2024, 5, 22)),
        ("May 22nd, 2024", date(2024, 5, 22)),
        ("22 May 2024", date(2024, 5, 22)),
        ("Wed, 22 Mar 2023", date(2023, 3, 22)),
        ("22-May-2024", date(2024, 5, 22)),
        ("3 Oct 24", date(2024, 10, 3)),
    ],
)
def test_dates_are_read_in_both_languages(text: str, expected: date) -> None:
    assert parse_date(text) == expected


def test_day_first_settles_dates_with_two_readings() -> None:
    assert parse_date("03/04/2024", day_first=True) == date(2024, 4, 3)
    assert parse_date("03/04/2024", day_first=False) == date(2024, 3, 4)


@pytest.mark.parametrize("day_first", [True, False])
def test_a_date_that_starts_with_the_year_has_one_reading(day_first: bool) -> None:
    assert parse_date("2024-03-04", day_first) == date(2024, 3, 4)
    assert parse_date("2024/03/04", day_first) == date(2024, 3, 4)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "31/02/2024",  # February never has 31 days
        "2024-02-31",
        "2024-13-01",  # there is no month 13, and we don't swap it with the day
        "22/05/2824",  # a misread year
        "22 ma1 2024",  # "mai" with a misread letter
        "22 mar5 2024",
        "1 12,50",  # a quantity and a price
        "12.50.24",
        "22/05-2024",
        "mai 2024",  # no day
        "22 mai",  # no year
        "2024",
        "1 234,50",
        "14:30",
        "Total",
        # Real words for a date, but they depend on the day you read them.
        "today",
        "hier",
        "30 jours",
        "in 3 days",
    ],
)
def test_an_incomplete_or_impossible_date_is_none(text: str) -> None:
    assert parse_date(text) is None
