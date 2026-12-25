"""Recognise currencies, and know how many decimals each one has."""

import re

from babel import Locale
from babel.numbers import get_currency_precision, get_territory_currencies

# The signs and words printed on invoices. "$" alone is read as US dollars.
SYMBOLS = {
    "€": "EUR",
    "$": "USD",
    "US$": "USD",
    "$US": "USD",
    "$ US": "USD",
    "CA$": "CAD",
    "C$": "CAD",
    "$CA": "CAD",
    "$ CA": "CAD",
    "£": "GBP",
    "£GB": "GBP",
    "¥": "JPY",
    "N$": "NAD",
    "DT": "TND",
}
EURO_WORDS = {
    word: "EUR" for name in ("euro", "euros", "eur") for word in (name, name.title(), name.upper())
}

# The official codes in use today, such as "EUR" or "TND", from Babel's list of countries.
# Codes must be in capitals, because "sur", "ils" and "all" are also ordinary words.
CODES = {
    code: code
    for territory in map(str, Locale("en").territories)
    if len(territory) == 2
    for code in get_territory_currencies(territory)
}

CURRENCIES = CODES | EURO_WORDS | SYMBOLS

# One letter is only a currency when an amount follows it: "R 120.00" but not "Room R".
LETTERS = {"R": "ZAR", "K": "ZMW"}

# Longest first, so that "US$" is recognised before "$".
_CURRENCY = "|".join(re.escape(name) for name in sorted(CURRENCIES, key=len, reverse=True))
_AT_THE_START = re.compile(rf"({_CURRENCY}|[RK](?=\s?[0-9]))\s*(.*)", re.DOTALL)
_AT_THE_END = re.compile(rf"(.*?)\s*({_CURRENCY})", re.DOTALL)


def parse_currency(text: str) -> str | None:
    return CURRENCIES.get(text.strip())


def currency_decimals(code: str) -> int:
    """How many digits follow the decimal mark in this currency."""
    return get_currency_precision(code)


def split_currency(text: str) -> tuple[str, str | None]:
    """Separate an amount from its currency: "€ 5" and "5 EUR" become ("5", "EUR")."""
    text = text.strip()
    if match := _AT_THE_START.fullmatch(text):
        return match[2], (CURRENCIES | LETTERS)[match[1]]
    if match := _AT_THE_END.fullmatch(text):
        return match[1], CURRENCIES[match[2]]
    return text, None
