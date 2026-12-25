import pytest

from app.extraction.currencies import currency_decimals, parse_currency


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
