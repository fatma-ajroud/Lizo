"""What can be done with invoices, whoever asks for it."""

import uuid
from hashlib import sha256
from pathlib import PurePosixPath

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.extraction.intake import inspect_pdf
from app.invoices.models import Invoice, StoredFile
from app.invoices.storage import Storage

MAX_NAME_LENGTH = 255


def create_invoice(
    session: Session, storage: Storage, owner_id: uuid.UUID, name: str, data: bytes
) -> tuple[Invoice, bool]:
    """Save an uploaded PDF. Returns the invoice, and whether it is new.

    Raises RejectedFile if Lizo cannot read the file.
    """
    inspect_pdf(data)
    fingerprint = sha256(data).hexdigest()

    if existing := _find_by_fingerprint(session, owner_id, fingerprint):
        return existing, False

    invoice_id = uuid.uuid4()
    invoice = Invoice(id=invoice_id, owner_id=owner_id)
    invoice.file = StoredFile(
        owner_id=owner_id,
        name=_clean_name(name),
        sha256=fingerprint,
        size_bytes=len(data),
        # Never built from the uploaded name, which can say anything.
        storage_key=f"invoices/{invoice_id}/original.pdf",
    )
    try:
        with session.begin_nested():  # if this fails, only this part is undone
            session.add(invoice)
    except IntegrityError:
        # The same file arrived twice at the same moment, and the other one was faster.
        if existing := _find_by_fingerprint(session, owner_id, fingerprint):
            return existing, False
        raise

    # Last, so that a failure here also undoes the invoice.
    storage.put(invoice.file.storage_key, data)
    return invoice, True


def _find_by_fingerprint(session: Session, owner_id: uuid.UUID, sha256: str) -> Invoice | None:
    return session.scalar(
        select(Invoice)
        .join(Invoice.file)
        .where(StoredFile.owner_id == owner_id, StoredFile.sha256 == sha256)
    )


def _clean_name(name: str) -> str:
    """Keep what a person should see: no folders and no invisible characters."""
    path = PurePosixPath(name.replace("\\", "/"))
    stem, suffix = (
        "".join(character for character in part if character.isprintable())
        for part in (path.stem, path.suffix)
    )
    if not stem:
        return "invoice.pdf"
    suffix = suffix[:10]
    return stem[: MAX_NAME_LENGTH - len(suffix)] + suffix
