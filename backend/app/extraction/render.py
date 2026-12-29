"""Draw a page as a picture, for the screen and for text recognition."""

from io import BytesIO

from app.extraction.pdfium import open_pdf

# A PDF can claim to be many metres wide, and its picture would fill the memory.
MAX_SIDE = 5000


def render_page(data: bytes, page: int, dpi: int = 150) -> bytes:
    """Return a PNG of the page, as a person sees it. The first page is number 1."""
    with open_pdf(data) as document:
        document.init_forms()  # also draw what was typed into form fields
        pdf_page = document[page - 1]
        try:
            scale = min(dpi / 72, (MAX_SIDE - 1) / max(pdf_page.get_size()))
            picture = pdf_page.render(scale=scale).to_pil()
        finally:
            pdf_page.close()
    file = BytesIO()
    picture.save(file, format="PNG")
    return file.getvalue()
