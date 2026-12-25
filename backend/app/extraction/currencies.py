"""Recognise currencies, and know how many decimals each one has."""

import re

from babel.numbers import get_currency_precision, list_currencies

# The signs printed on English and French invoices. "$" alone is read as US dollars.
SYMBOLS = {
    "€": "EUR",
    "$": "USD",
    "US$": "USD",
    "$US": "USD",
    "CA$": "CAD",
    "$CA": "CAD",
    "£": "GBP",
    "£GB": "GBP",
    "¥": "JPY",
    "DT": "TND",
}

# Babel knows every official code, such as "EUR" or "TND".
CURRENCIES = SYMBOLS | {code: code for code in list_currencies()}

# Longest first, so that "US$" is recognised before "$".
_CURRENCY = "|".join(re.escape(name) for name in sorted(CURRENCIES, key=len, reverse=True))
_CURRENCY_AT_AN_END = re.compile(rf"^(?:{_CURRENCY})|(?:{_CURRENCY})$", re.IGNORECASE)


def parse_currency(text: str) -> str | None:
    return CURRENCIES.get(text.strip().upper())


def currency_decimals(code: str) -> int:
    """How many digits follow the decimal mark in this currency."""
    return get_currency_precision(code)


def remove_currency(text: str) -> str:
    """Take the currency off either end of an amount: "€ 5" and "5 EUR" become "5"."""
    return _CURRENCY_AT_AN_END.sub("", text.strip()).strip()
