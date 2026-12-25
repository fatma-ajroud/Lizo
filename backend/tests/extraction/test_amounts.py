from decimal import Decimal

import pytest

from app.extraction.values import currency_decimals, parse_amount, parse_currency


@pytest.mark.parametrize(
    ("text", "decimals", "expected"),
    [
        # French style: spaces between thousands, comma before the cents.
        ("1 234,50", 2, "1234.50"),
        ("1\u00a0234,50 €", 2, "1234.50"),  # \u00a0 is a space that never breaks a line
        ("1\u202f234\u202f567,89", 2, "1234567.89"),  # \u202f is the narrow version
        ("1.234,50 EUR", 2, "1234.50"),
        # English style: commas between thousands, point before the cents.
        ("$1,234.50", 2, "1234.50"),
        ("1,234,567", 2, "1234567"),
        # Three digits after a comma: thousands in euros, but decimals in dinars.
        ("1,234", 2, "1234"),
        ("1,234", 3, "1.234"),
        ("12 345,678 DT", 3, "12345.678"),
        ("0,123", 2, "0.123"),  # a unit price: thousands never start with 0
        ("500 $US", 2, "500"),
        ("SEK 1,500.00", 2, "1500.00"),
        # Negative amounts, for example on credit notes.
        ("(120.00)", 2, "-120.00"),
        ("-120,00", 2, "-120.00"),
        ("-$120.00", 2, "-120.00"),
        ("120,00-", 2, "-120.00"),
        # Zero is a real amount.
        ("0,00", 2, "0.00"),
    ],
)
def test_amounts_are_read_exactly(text: str, decimals: int, expected: str) -> None:
    assert parse_amount(text, decimals) == Decimal(expected)


@pytest.mark.parametrize(
    "text", ["", "N/A", "abc", "--", "12,34,5", "1 2 3", "Total 120,00", "1234,567", "-5-"]
)
def test_an_unreadable_amount_is_none_and_never_zero(text: str) -> None:
    assert parse_amount(text) is None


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
