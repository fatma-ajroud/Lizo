"""Web addresses for invoices. The work itself is done in app/invoices/service.py."""

import uuid

from fastapi import APIRouter, Response, UploadFile
from pydantic import BaseModel, ConfigDict

from app.accounts.models import LOCAL_USER_ID
from app.api.dependencies import SessionDep, StorageDep
from app.api.errors import RejectionBody
from app.extraction.intake import MAX_BYTES
from app.invoices.models import Invoice, InvoiceStatus
from app.invoices.service import create_invoice

# A form adds a little text around the file, so the whole request may be slightly larger.
MAX_REQUEST_BYTES = MAX_BYTES + 64 * 1024

router = APIRouter(prefix="/api/invoices", tags=["invoices"])


class InvoiceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: InvoiceStatus


@router.post(
    "",
    status_code=201,
    response_model=InvoiceSummary,
    max_body_size=MAX_REQUEST_BYTES,
    responses={
        200: {"model": InvoiceSummary, "description": "This file was already uploaded"},
        413: {"description": "The file is too large"},
        415: {"model": RejectionBody, "description": "The file is not a PDF"},
        422: {"model": RejectionBody, "description": "The PDF cannot be used"},
    },
)
def upload_invoice(
    file: UploadFile, response: Response, session: SessionDep, storage: StorageDep
) -> Invoice:
    """Upload a PDF invoice. The same file sent twice gives the same invoice."""
    # A plain "def" runs in its own thread, so a slow PDF never blocks other people.
    data = file.file.read()
    invoice, is_new = create_invoice(session, storage, LOCAL_USER_ID, file.filename or "", data)
    if not is_new:
        response.status_code = 200
    return invoice
