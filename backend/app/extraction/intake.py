"""Step 1, take in: accept only files that Lizo can read."""

from dataclasses import dataclass
from enum import StrEnum

from pypdfium2 import PdfiumError
from pypdfium2.raw import FPDF_ERR_PASSWORD

from app.extraction.pdfium import open_pdf

MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 20


class Rejection(StrEnum):
    NOT_A_PDF = "not_a_pdf"
    LOCKED = "locked"
    DAMAGED = "damaged"
    TOO_LARGE = "too_large"
    TOO_MANY_PAGES = "too_many_pages"


MESSAGES = {
    Rejection.NOT_A_PDF: "This file is not a PDF.",
    Rejection.LOCKED: "This PDF is protected by a password. Remove the password and try again.",
    Rejection.DAMAGED: "This PDF is damaged or incomplete. Try to download or export it again.",
    Rejection.TOO_LARGE: f"This file is larger than {MAX_BYTES // 1024**2} MB.",
    Rejection.TOO_MANY_PAGES: f"This PDF has more than {MAX_PAGES} pages.",
}


class RejectedFile(Exception):
    """The file cannot be accepted. The message is written for the person who sent it."""

    def __init__(self, code: Rejection) -> None:
        self.code = code
        self.message = MESSAGES[code]
        super().__init__(self.message)


@dataclass(frozen=True)
class PdfInfo:
    page_count: int


def inspect_pdf(data: bytes) -> PdfInfo:
    """Look inside the file, because its name and type can say anything."""
    if len(data) > MAX_BYTES:
        raise RejectedFile(Rejection.TOO_LARGE)
    # The PDF format allows a few bytes before its signature.
    if b"%PDF-" not in data[:1024]:
        raise RejectedFile(Rejection.NOT_A_PDF)

    try:
        with open_pdf(data) as document:
            page_count = len(document)
            if page_count > MAX_PAGES:
                raise RejectedFile(Rejection.TOO_MANY_PAGES)
            for number in range(page_count):
                document[number].close()  # opening a page fails if it is damaged
    except PdfiumError as error:
        locked = error.err_code == FPDF_ERR_PASSWORD
        raise RejectedFile(Rejection.LOCKED if locked else Rejection.DAMAGED) from error

    if page_count == 0:
        raise RejectedFile(Rejection.DAMAGED)
    return PdfInfo(page_count)
