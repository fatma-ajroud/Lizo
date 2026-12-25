from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

import pytest
from obstore.store import MemoryStore
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.accounts.models import LOCAL_USER_ID, User
from app.db import session_scope
from app.extraction.intake import RejectedFile
from app.invoices.models import Invoice, InvoiceStatus
from app.invoices.service import create_invoice
from app.invoices.storage import Storage, local_storage
from tests.make_pdf import make_invoice_pdf

PDF = make_invoice_pdf()


@pytest.fixture
def storage() -> Storage:
    """Keeps files in memory, so the test leaves nothing on the disk."""
    return Storage(MemoryStore())


def count_invoices(session: Session) -> int | None:
    return session.scalar(select(func.count()).select_from(Invoice))


def test_a_new_invoice_is_saved_with_its_file(session: Session, storage: Storage) -> None:
    invoice, is_new = create_invoice(session, storage, LOCAL_USER_ID, "Facture mai.pdf", PDF)

    assert is_new
    assert invoice.status is InvoiceStatus.PROCESSING
    assert invoice.file.name == "Facture mai.pdf"
    assert invoice.file.size_bytes == len(PDF)
    assert invoice.file.sha256 == sha256(PDF).hexdigest()
    assert storage.get(invoice.file.storage_key) == PDF


def test_the_same_file_opens_the_first_invoice(session: Session, storage: Storage) -> None:
    first, _ = create_invoice(session, storage, LOCAL_USER_ID, "invoice.pdf", PDF)
    second, is_new = create_invoice(session, storage, LOCAL_USER_ID, "copy.pdf", PDF)

    assert not is_new
    assert second.id == first.id
    assert count_invoices(session) == 1


def test_another_owner_gets_their_own_invoice(session: Session, storage: Storage) -> None:
    other = User(email="other@lizo.invalid")
    session.add(other)
    session.flush()

    mine, _ = create_invoice(session, storage, LOCAL_USER_ID, "invoice.pdf", PDF)
    theirs, is_new = create_invoice(session, storage, other.id, "invoice.pdf", PDF)

    assert is_new
    assert theirs.id != mine.id


def test_a_refused_file_saves_nothing(session: Session, storage: Storage) -> None:
    with pytest.raises(RejectedFile):
        create_invoice(session, storage, LOCAL_USER_ID, "invoice.pdf", b"not a PDF")

    assert count_invoices(session) == 0


@pytest.mark.parametrize(
    ("sent", "saved"),
    [
        ("../../windows/system.pdf", "system.pdf"),
        ("C:\\Users\\me\\invoice.pdf", "invoice.pdf"),
        ("in\x00voice\n.pdf", "invoice.pdf"),  # characters that cannot be shown
        ("", "invoice.pdf"),
        ("a" * 300 + ".pdf", "a" * 251 + ".pdf"),
    ],
)
def test_the_name_is_cleaned_and_never_used_as_an_address(
    session: Session, storage: Storage, sent: str, saved: str
) -> None:
    invoice, _ = create_invoice(session, storage, LOCAL_USER_ID, sent, PDF)

    assert invoice.file.name == saved
    assert invoice.file.storage_key == f"invoices/{invoice.id}/original.pdf"


def test_the_same_file_sent_twice_at_the_same_moment(engine: Engine, storage: Storage) -> None:
    def upload(_: int) -> tuple[str, bool]:
        with session_scope(engine) as session:
            invoice, is_new = create_invoice(session, storage, LOCAL_USER_ID, "a.pdf", PDF)
            return str(invoice.id), is_new

    try:
        with ThreadPoolExecutor(8) as threads:
            results = list(threads.map(upload, range(8)))
        assert len({invoice_id for invoice_id, _ in results}) == 1
        assert sum(is_new for _, is_new in results) == 1
    finally:
        with session_scope(engine) as session:  # this test really saves, so it cleans up
            for invoice in session.scalars(select(Invoice)):
                session.delete(invoice)


def test_files_on_the_disk(tmp_path: Path) -> None:
    storage = local_storage(tmp_path / "new folder")

    storage.put("invoices/1/original.pdf", PDF)
    assert storage.get("invoices/1/original.pdf") == PDF
    assert (tmp_path / "new folder/invoices/1/original.pdf").read_bytes() == PDF

    storage.delete("invoices/1/original.pdf")
    with pytest.raises(FileNotFoundError):
        storage.get("invoices/1/original.pdf")
    storage.delete("invoices/1/original.pdf")  # already gone, so nothing to do


def test_an_address_cannot_leave_the_folder(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="path"):
        local_storage(tmp_path / "files").put("../outside.pdf", PDF)
