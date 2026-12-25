"""Read amounts written in English or French style."""

import re
from decimal import Decimal

from app.extraction.currencies import currency_decimals, split_currency

# Every sign used as a space between thousands: no-break, narrow no-break, thin, apostrophes.
_SPACES = re.compile("[\u00a0\u202f\u2009'\u2019]")
# The longer dashes and the mathematical minus sign.
_DASHES = re.compile("[\u2013\u2014\u2212]")


def parse_amount(text: str, decimals: int = 2) -> Decimal | None:
    """Read an amount in English or French style. Unclear text gives None, never a guess.

    decimals is used when no currency is printed next to the amount.
    """
    text = _DASHES.sub("-", _SPACES.sub(" ", text))

    # The currency can be outside the minus sign, "$-5", or inside it, "-$5".
    text, currency = split_currency(text)
    text, negative = _split_minus(text)
    if currency is None:
        text, currency = split_currency(text)
    if currency is not None:
        decimals = currency_decimals(currency)

    number = _plain_number(text, decimals)
    if number is None:
        return None
    return -Decimal(number) if negative else Decimal(number)


def _split_minus(text: str) -> tuple[str, bool]:
    """Accountants write a negative amount as "-5", "5-" or "(5)"."""
    if text.startswith("(") and text.endswith(")"):
        return text[1:-1].strip(), True
    if text.startswith("-"):
        return text[1:].strip(), True
    if text.endswith("-"):
        return text[:-1].strip(), True
    return text, False


def _plain_number(text: str, decimals: int) -> str | None:
    """Rewrite "1 234,50" or "1,234.50" as "1234.50"."""
    mark = _decimal_mark(text, decimals)
    whole, _, fraction = text.rpartition(mark) if mark else (text, "", "")

    # Either digits only, or groups of three with the same separator everywhere.
    if not re.fullmatch(r"[0-9]+|[0-9]{1,3}(?:([ .,])[0-9]{3})(?:\1[0-9]{3})*", whole):
        return None
    if mark and not re.fullmatch(r"[0-9]+", fraction):
        return None

    digits = re.sub(r"[ .,]", "", whole)
    return f"{digits}.{fraction}" if mark else digits


def _decimal_mark(text: str, decimals: int) -> str | None:
    """Find which sign separates the cents, if there is one."""
    marks = re.findall(r"[.,]", text)
    if not marks:
        return None

    last = str(marks[-1])
    if len(set(marks)) == 2:  # "1,234.50": the last sign is the decimal mark
        return last
    if len(marks) > 1:  # "1,234,567": the same sign twice can only separate thousands
        return None

    three_digits_follow = re.search(r"[.,][0-9]{3}$", text) is not None
    could_be_thousands = " " not in text and not text.startswith("0")
    if three_digits_follow and could_be_thousands and decimals != 3:  # "1,234"
        return None
    return last
