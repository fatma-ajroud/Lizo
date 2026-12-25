"""Open PDF files with PDFium, the PDF engine of the Chrome browser."""

from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock

import pypdfium2

# PDFium can only do one thing at a time, and the web server handles requests in parallel.
_LOCK = Lock()


@contextmanager
def open_pdf(data: bytes) -> Iterator[pypdfium2.PdfDocument]:
    """Close the file at the end, because PDFium keeps memory that Python cannot free."""
    with _LOCK:
        document = pypdfium2.PdfDocument(data)
        try:
            yield document
        finally:
            document.close()
