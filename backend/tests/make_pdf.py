"""Draw small invoices for the tests, so no real invoice is ever needed."""

from collections.abc import Sequence
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.pdfgen.canvas import Canvas

LINES = (
    "Atelier Dupont SARL",
    "Facture FAC-2024-001",
    "Date : 22/05/2024",
    "Total HT 1 234,50 €",
    "TVA 20 % 246,90 €",
    "Total TTC 1 481,40 €",
)


def make_invoice_pdf(
    lines: Sequence[str] = LINES, pages: int = 1, password: str | None = None
) -> bytes:
    file = BytesIO()
    encryption = StandardEncryption(password) if password else None
    # invariant: the same invoice always gives exactly the same file.
    canvas = Canvas(file, pagesize=A4, encrypt=encryption, invariant=1)
    for _ in range(pages):
        for number, line in enumerate(lines):
            canvas.drawString(72, 770 - 20 * number, line)
        canvas.showPage()
    canvas.save()
    return file.getvalue()
