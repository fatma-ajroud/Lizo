"""A possible value for a field, and the words that prove it."""

from dataclasses import dataclass

from app.extraction.types import FieldName, Method


@dataclass(frozen=True)
class Suggestion:
    """Values always look the same: "1234.50", "2024-05-22" and "EUR"."""

    field: FieldName
    value: str
    method: Method
    word_ids: tuple[int, ...]
