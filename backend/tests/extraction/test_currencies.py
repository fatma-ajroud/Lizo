import pytest

from app.extraction.currencies import currency_decimals, parse_currency, split_currency


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("€", "EUR"),
        ("eur", "EUR"),
        ("£", "GBP"),
        ("$", "USD"),
        ("US$", "USD"),
        ("$US", "USD"),  # French style
        ("$CA", "CAD"),
        ("DT", "TND"),
        (" TND ", "TND"),
        ("SEK", "SEK"),
        ("euros", "EUR"),
        ("$ CA", "CAD"),
        ("N$", "NAD"),
        # Ordinary words that look like currency codes.
        ("sur", None),
        ("ils", None),
        ("All", None),
        ("XXX", None),  # the official code for "no currency"
        ("SUR", None),  # the Soviet rouble, gone since 1993
        ("R", None),  # too short to be sure without an amount
        ("Total", None),
        ("", None),
    ],
)
def test_currencies(text: str, expected: str | None) -> None:
    assert parse_currency(text) == expected


@pytest.mark.parametrize(
    ("code", "expected"), [("EUR", 2), ("USD", 2), ("TND", 3), ("JPY", 0), ("KWD", 3)]
)
def test_number_of_decimals_depends_on_the_currency(code: str, expected: int) -> None:
    assert currency_decimals(code) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("€ 5", ("5", "EUR")),
        ("5 euros", ("5", "EUR")),
        ("N$498.00", ("498.00", "NAD")),
        ("R 22 962,88", ("22 962,88", "ZAR")),
        ("K1,200.00", ("1,200.00", "ZMW")),
        ("5 K", ("5 K", None)),  # after a number, "K" often means thousands
        ("120,00", ("120,00", None)),
    ],
)
def test_the_currency_is_split_from_the_amount(text: str, expected: tuple[str, str | None]) -> None:
    assert split_currency(text) == expected
