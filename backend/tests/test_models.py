import uuid

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import LOCAL_USER_ID, User
from app.invoices.models import Invoice, InvoiceStatus, StoredFile


def add_invoice(session: Session, owner_id: uuid.UUID, sha256: str = "a" * 64) -> Invoice:
    invoice = Invoice(owner_id=owner_id)
    invoice.file = StoredFile(
        owner_id=owner_id, name="invoice.pdf", sha256=sha256, size_bytes=1200, storage_key="k"
    )
    session.add(invoice)
    session.flush()
    return invoice


def test_the_local_user_exists(session: Session) -> None:
    user = session.get_one(User, LOCAL_USER_ID)

    assert user.email == "local@lizo.invalid"


def test_new_invoice_is_processing(session: Session) -> None:
    invoice = add_invoice(session, LOCAL_USER_ID)
    session.refresh(invoice)

    assert invoice.status is InvoiceStatus.PROCESSING
    assert invoice.created_at.tzinfo is not None


def test_same_file_twice_is_refused_for_one_owner(session: Session) -> None:
    add_invoice(session, LOCAL_USER_ID)

    with pytest.raises(IntegrityError, match="uq_files_owner_id_sha256"):
        add_invoice(session, LOCAL_USER_ID)


def test_two_owners_can_have_the_same_file(session: Session) -> None:
    other = User(email="other@lizo.invalid")
    session.add(other)
    session.flush()

    add_invoice(session, LOCAL_USER_ID)
    add_invoice(session, other.id)

    assert session.scalar(select(func.count()).select_from(StoredFile)) == 2


def test_deleting_an_invoice_deletes_its_file(session: Session) -> None:
    invoice = add_invoice(session, LOCAL_USER_ID)

    session.delete(invoice)
    session.flush()

    assert session.scalar(select(func.count()).select_from(StoredFile)) == 0


def test_the_database_refuses_an_unknown_status(session: Session) -> None:
    add_invoice(session, LOCAL_USER_ID)

    with pytest.raises(IntegrityError, match="ck_invoices_status"):
        session.execute(text("UPDATE invoices SET status = 'almost done'"))
