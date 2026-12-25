from datetime import date
from decimal import Decimal

import pytest

from app.extraction.types import Confidence, FieldName
from evaluation.dataset import Expected
from evaluation.score import Answer, Outcome, Result, score_case, summarize

EXPECTED = Expected(
    seller="Société Générale",
    number="FAC-2024-001",
    issue_date=date(2024, 5, 22),
    currency="EUR",
    net=Decimal("1234.50"),
    tax=None,
    total=Decimal("1481.40"),
)


def outcome_of(field: FieldName, value: str | None) -> Outcome:
    return score_case(EXPECTED, {field: Answer(value, Confidence.CHECK)})[field]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        (FieldName.NET, "1234.5"),
        (FieldName.ISSUE_DATE, "2024-05-22"),
        (FieldName.CURRENCY, "EUR"),
        (FieldName.NUMBER, "fac 2024 001"),
        (FieldName.NUMBER, "FAC2024001"),
        (FieldName.SELLER, "SOCIETE GENERALE"),
        (FieldName.SELLER, "Societe Generaie"),  # one misread letter
    ],
)
def test_correct_answers(field: FieldName, value: str) -> None:
    assert outcome_of(field, value) is Outcome.CORRECT


@pytest.mark.parametrize(
    ("field", "value"),
    [
        (FieldName.NET, "1234.51"),  # one cent is enough to be wrong
        (FieldName.NET, "not a number"),
        (FieldName.ISSUE_DATE, "2024-05-23"),
        (FieldName.ISSUE_DATE, "22/05/2024"),  # dates must arrive as year-month-day
        (FieldName.CURRENCY, "USD"),
        (FieldName.NUMBER, "FAC-2024-007"),  # 92% alike, but another invoice
        (FieldName.SELLER, "Crédit Lyonnais"),
        (FieldName.TAX, "0.00"),  # the invoice shows no tax, so this was invented
    ],
)
def test_wrong_answers(field: FieldName, value: str) -> None:
    assert outcome_of(field, value) is Outcome.WRONG


def test_no_answer_is_missing_and_never_wrong() -> None:
    assert outcome_of(FieldName.TOTAL, None) is Outcome.MISSING
    assert score_case(EXPECTED, {})[FieldName.TOTAL] is Outcome.MISSING


def test_no_answer_cannot_be_verified() -> None:
    with pytest.raises(ValueError, match="verified"):
        Answer(None, Confidence.VERIFIED)


def test_no_answer_is_right_when_the_invoice_shows_nothing() -> None:
    assert outcome_of(FieldName.TAX, None) is Outcome.CORRECTLY_EMPTY


def result(
    case_id: str,
    outcome: Outcome,
    confidence: Confidence = Confidence.CHECK,
    field: FieldName = FieldName.TOTAL,
    language: str = "en",
) -> Result:
    return Result(case_id, language, "clean", field, outcome, confidence)


def test_verified_wrong_rate_only_looks_at_verified_values() -> None:
    report = summarize(
        [
            result("a", Outcome.CORRECT, Confidence.VERIFIED),
            result("b", Outcome.CORRECT, Confidence.VERIFIED),
            result("c", Outcome.CORRECT, Confidence.VERIFIED),
            result("d", Outcome.WRONG, Confidence.VERIFIED),
            result("e", Outcome.WRONG, Confidence.CHECK),
        ]
    )
    assert report.overall.verified_wrong_rate == 0.25


def test_verified_wrong_rate_is_unknown_when_nothing_is_verified() -> None:
    assert summarize([result("a", Outcome.WRONG)]).overall.verified_wrong_rate is None


def test_report_counts_invoices_and_groups_results() -> None:
    report = summarize(
        [
            result("a", Outcome.CORRECT),
            result("a", Outcome.CORRECTLY_EMPTY, field=FieldName.TAX),
            result("b", Outcome.MISSING, language="fr"),
        ]
    )
    assert report.overall.invoices == 2
    assert report.overall.accuracy == pytest.approx(2 / 3)
    assert report.by_field["total"].invoices == 2
    assert report.by_field["tax"].accuracy == 1
    assert report.by_language["fr"].missing == 1
    assert report.by_condition["clean"].invoices == 2
