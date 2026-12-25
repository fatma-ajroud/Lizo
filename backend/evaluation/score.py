"""Compare Lizo's answers with the correct ones."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import StrEnum

from pydantic import BaseModel, computed_field
from rapidfuzz import fuzz

from app.extraction.text import normalize_text
from app.extraction.types import Confidence, FieldName
from evaluation.dataset import Expected

# Scanners misread letters, so a seller's name may differ a little. Nothing else may.
SELLER_SIMILARITY = 90


class Outcome(StrEnum):
    CORRECT = "correct"
    WRONG = "wrong"
    MISSING = "missing"
    CORRECTLY_EMPTY = "correctly_empty"


@dataclass(frozen=True)
class Answer:
    """What Lizo found: amounts look like "1234.50" and dates like "2024-05-22"."""

    value: str | None
    confidence: Confidence

    def __post_init__(self) -> None:
        # Otherwise, empty answers would make the safety figure look better than it is.
        if self.value is None and self.confidence is Confidence.VERIFIED:
            raise ValueError("an empty answer cannot be verified")


NO_ANSWER = Answer(None, Confidence.UNKNOWN)


@dataclass(frozen=True)
class Result:
    """How one field of one invoice went."""

    case_id: str
    language: str
    condition: str
    field: FieldName
    outcome: Outcome
    confidence: Confidence


class Tally(BaseModel):
    """Counts for a group of results, such as every French invoice."""

    invoices: int
    correct: int
    wrong: int
    missing: int
    correctly_empty: int
    verified: int
    verified_wrong: int

    @computed_field  # type: ignore[prop-decorator]
    @property
    def accuracy(self) -> float:
        right = self.correct + self.correctly_empty
        return right / (right + self.wrong + self.missing)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def verified_wrong_rate(self) -> float | None:
        """The main safety figure: how often is a value marked Verified wrong?"""
        return self.verified_wrong / self.verified if self.verified else None


class Report(BaseModel):
    overall: Tally
    by_field: dict[str, Tally]
    by_language: dict[str, Tally]
    by_condition: dict[str, Tally]


def score_case(expected: Expected, answers: Mapping[FieldName, Answer]) -> dict[FieldName, Outcome]:
    return {
        field: _score(getattr(expected, field), answers.get(field, NO_ANSWER).value, field)
        for field in FieldName
    }


def summarize(results: Iterable[Result]) -> Report:
    results = list(results)
    return Report(
        overall=_tally(results),
        by_field=_group(results, lambda result: result.field.value),
        by_language=_group(results, lambda result: result.language),
        by_condition=_group(results, lambda result: result.condition),
    )


def _score(expected: str | date | Decimal | None, value: str | None, field: FieldName) -> Outcome:
    if value is None:
        return Outcome.CORRECTLY_EMPTY if expected is None else Outcome.MISSING
    if expected is None:
        return Outcome.WRONG
    return Outcome.CORRECT if _matches(expected, value, field) else Outcome.WRONG


def _matches(expected: str | date | Decimal, value: str, field: FieldName) -> bool:
    if isinstance(expected, Decimal):
        try:
            return Decimal(value) == expected
        except InvalidOperation:
            return False
    if isinstance(expected, date):
        return value == expected.isoformat()
    if field is FieldName.SELLER:
        similarity = fuzz.ratio(normalize_text(value), normalize_text(expected))
        return similarity >= SELLER_SIMILARITY
    return _letters_and_digits(value) == _letters_and_digits(expected)


def _letters_and_digits(text: str) -> str:
    return normalize_text(text).replace(" ", "")


def _tally(results: list[Result]) -> Tally:
    outcomes = [result.outcome for result in results]
    verified = [result for result in results if result.confidence is Confidence.VERIFIED]
    return Tally(
        invoices=len({result.case_id for result in results}),
        correct=outcomes.count(Outcome.CORRECT),
        wrong=outcomes.count(Outcome.WRONG),
        missing=outcomes.count(Outcome.MISSING),
        correctly_empty=outcomes.count(Outcome.CORRECTLY_EMPTY),
        verified=len(verified),
        verified_wrong=sum(result.outcome is Outcome.WRONG for result in verified),
    )


def _group(results: list[Result], key: Callable[[Result], str]) -> dict[str, Tally]:
    groups: dict[str, list[Result]] = defaultdict(list)
    for result in results:
        groups[key(result)].append(result)
    return {name: _tally(group) for name, group in groups.items()}
