from concurrent.futures import ThreadPoolExecutor

import pytest

from app.extraction.intake import MAX_BYTES, PdfInfo, RejectedFile, Rejection, inspect_pdf
from tests.make_pdf import make_invoice_pdf


@pytest.mark.parametrize("pages", [1, 20])
def test_a_good_pdf_is_accepted(pages: int) -> None:
    assert inspect_pdf(make_invoice_pdf(pages=pages)) == PdfInfo(page_count=pages)


def test_a_few_bytes_before_the_pdf_are_accepted() -> None:
    assert inspect_pdf(b"\r\n" + make_invoice_pdf()).page_count == 1


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"", Rejection.NOT_A_PDF),
        (b"Just text, whatever the file is called", Rejection.NOT_A_PDF),
        (b"\x89PNG\r\n\x1a\n", Rejection.NOT_A_PDF),
        (make_invoice_pdf(password="secret"), Rejection.LOCKED),
        (make_invoice_pdf()[:600], Rejection.DAMAGED),
        (b"%PDF-1.7 and nothing else", Rejection.DAMAGED),
        (make_invoice_pdf(pages=21), Rejection.TOO_MANY_PAGES),
        (b"%PDF-1.7" + b" " * MAX_BYTES, Rejection.TOO_LARGE),
    ],
    ids=["empty", "text", "picture", "locked", "cut", "only a header", "21 pages", "20 MB"],
)
def test_a_bad_file_is_refused_with_the_reason(data: bytes, code: Rejection) -> None:
    with pytest.raises(RejectedFile) as error:
        inspect_pdf(data)
    assert error.value.code is code
    assert error.value.message


def test_several_files_at_the_same_time() -> None:
    files = [make_invoice_pdf(pages=pages) for pages in range(1, 21)] * 5
    with ThreadPoolExecutor(8) as threads:
        counts = [info.page_count for info in threads.map(inspect_pdf, files)]
    assert counts == list(range(1, 21)) * 5
