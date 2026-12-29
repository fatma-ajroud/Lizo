"""Read the value printed beside a label. Each reader returns None if there is none."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.extraction.amounts import parse_amount
from app.extraction.currencies import LETTERS, currency_decimals, parse_currency, split_currency
from app.extraction.dates import parse_date
from app.extraction.label_search import Part
from app.extraction.types import Word

LONGEST_DATE = 5  # words, as in "Monday, 22 May 2024"

_ENDS_WITH_CENTS = re.compile(r"[.,]\d{2,3}\D*$")


@dataclass(frozen=True)
class Value:
    text: str
    words: tuple[Word, ...]
    currency: "Value | None" = None  # printed with an amount


def read_amount(parts: Sequence[Part]) -> Value | None:
    """The last amount is the right one: "VAT 20% on 500.00: 100.00"."""
    for index in reversed(range(len(parts))):
        before = parts[index - 1] if index > 0 else None
        after = parts[index + 1] if index + 1 < len(parts) else None
        if amount := _amount_at(parts[index], before, after):
            return amount
    return None


def _amount_at(part: Part, before: Part | None, after: Part | None) -> Value | None:
    is_rate = "%" in part.text or (after is not None and after.text.startswith("%"))
    if is_rate or not re.search(r"\d", part.text):
        return None

    text = part.text.rstrip(":;")
    words: tuple[Word, ...] = (part.word,)
    currency = _currency_near(part, before, after)
    if before and before.text.startswith("-") and (before.text == "-" or currency):
        text, words = f"-{text}", (before.word, part.word)  # "-€ 50.00"

    # "293" alone can be anything. Money has cents or a currency.
    if not currency and not _ENDS_WITH_CENTS.search(text):
        return None
    amount = parse_amount(text, currency_decimals(currency.text) if currency else 2)
    return Value(str(amount), words, currency) if amount is not None else None


def _currency_near(part: Part, before: Part | None, after: Part | None) -> Value | None:
    if code := split_currency(part.text.strip("-()"))[1]:
        return Value(code, (part.word,))
    if before:
        sign = before.text.lstrip("-")
        if code := parse_currency(sign) or LETTERS.get(sign):
            return Value(code, (before.word,))
    if after and (code := parse_currency(after.text)):
        return Value(code, (after.word,))
    return None


def read_date(parts: Sequence[Part], day_first: bool) -> Value | None:
    """The date must come directly after the label."""
    parts = _with_text(parts)
    for length in range(min(LONGEST_DATE, len(parts)), 0, -1):
        text = " ".join(part.text for part in parts[:length]).strip(" ,;:")
        if found := parse_date(text, day_first):
            return Value(found.isoformat(), tuple(part.word for part in parts[:length]))
    return None


def read_number(parts: Sequence[Part]) -> Value | None:
    """An invoice number is one word with a digit in it, and it is not a date."""
    parts = _with_text(parts)
    if not parts:
        return None
    word = parts[0].word
    text = "".join(part.text for part in parts if part.word is word)  # "N°8667" is two parts
    text = text.strip(" ,;:.")
    if not re.search(r"\d", text) or parse_date(text):
        return None
    return Value(text, (word,))


def read_currency(parts: Sequence[Part]) -> Value | None:
    for part in parts:
        if code := parse_currency(part.text):
            return Value(code, (part.word,))
    return None


def _with_text(parts: Sequence[Part]) -> list[Part]:
    """Skip signs that stand alone, such as ":"."""
    return [part for part in parts if part.names]
