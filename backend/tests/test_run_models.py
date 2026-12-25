import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import LOCAL_USER_ID
from app.extraction.types import Confidence, FieldName, Method
from app.invoices.models import Invoice, Page
from app.invoices.run_models import FieldValueRow, Run, RunState, SuggestionRow, WordRow


@pytest.fixture
def run(session: Session) -> Run:
    invoice = Invoice(owner_id=LOCAL_USER_ID)
    session.add(invoice)
    session.flush()
    new_run = Run(invoice_id=invoice.id)
    session.add(new_run)
    session.flush()
    return new_run


def word(run_id: uuid.UUID, x1: float = 0.3) -> WordRow:
    return WordRow(
        run_id=run_id, id=0, page=1, text="20,00", x0=0.2, y0=0.5, x1=x1, y1=0.6, score=1
    )


def test_new_run_is_running(session: Session, run: Run) -> None:
    session.refresh(run)

    assert run.state is RunState.RUNNING
    assert run.finished_at is None
    assert run.versions == {}


def test_a_value_keeps_its_source_words(session: Session, run: Run) -> None:
    session.add(
        FieldValueRow(
            run_id=run.id,
            field=FieldName.TOTAL,
            value="1234.50",
            confidence=Confidence.VERIFIED,
            reason="Rules and model agree",
            word_ids=[14, 15],
        )
    )
    session.flush()
    session.expire_all()

    saved = session.get_one(FieldValueRow, (run.id, FieldName.TOTAL))
    assert saved.value == "1234.50"
    assert saved.word_ids == [14, 15]


def test_a_missing_value_stays_empty(session: Session, run: Run) -> None:
    session.add(
        FieldValueRow(
            run_id=run.id,
            field=FieldName.TAX,
            value=None,
            confidence=Confidence.UNKNOWN,
            reason="Not found",
            word_ids=[],
        )
    )
    session.flush()
    session.expire_all()

    assert session.get_one(FieldValueRow, (run.id, FieldName.TAX)).value is None


@pytest.mark.parametrize(
    ("value", "confidence"), [(None, Confidence.VERIFIED), ("0.00", Confidence.UNKNOWN)]
)
def test_only_an_empty_value_is_unknown(
    session: Session, run: Run, value: str | None, confidence: Confidence
) -> None:
    session.add(
        FieldValueRow(
            run_id=run.id,
            field=FieldName.TAX,
            value=value,
            confidence=confidence,
            reason="",
            word_ids=[],
        )
    )

    with pytest.raises(IntegrityError, match="ck_field_values_unknown_is_empty"):
        session.flush()


def test_a_blank_value_is_refused(session: Session, run: Run) -> None:
    session.add(
        FieldValueRow(
            run_id=run.id,
            field=FieldName.TOTAL,
            value="",
            confidence=Confidence.VERIFIED,
            reason="",
            word_ids=[],
        )
    )

    with pytest.raises(IntegrityError, match="ck_field_values_not_blank"):
        session.flush()


def test_a_word_outside_the_page_is_refused(session: Session, run: Run) -> None:
    session.add(word(run.id, x1=1.2))

    with pytest.raises(IntegrityError, match="ck_words_inside_page"):
        session.flush()


def test_deleting_an_invoice_deletes_everything_read_from_it(session: Session, run: Run) -> None:
    invoice = session.get_one(Invoice, run.invoice_id)
    invoice.current_run_id = run.id
    session.add_all(
        [
            Page(invoice_id=invoice.id, number=1, width=1240, height=1754, image_key="p1"),
            word(run.id),
            SuggestionRow(
                run_id=run.id,
                field=FieldName.TAX,
                value="20.00",
                method=Method.RULES,
                word_ids=[0],
            ),
        ]
    )
    session.flush()

    session.delete(invoice)
    session.flush()

    for table in (Page, Run, WordRow, SuggestionRow):
        assert session.scalar(select(func.count()).select_from(table)) == 0
