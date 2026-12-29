from collections.abc import Callable
from io import BytesIO

import pytest
from PIL import Image, ImageOps
from reportlab.pdfgen.canvas import Canvas

from app.extraction.pdf_text import read_words
from app.extraction.render import MAX_SIDE, render_page
from tests.make_pdf import make_invoice_pdf

WIDTH, HEIGHT = 600, 800


def draw(*steps: Callable[[Canvas], object], size: tuple[float, float] = (WIDTH, HEIGHT)) -> bytes:
    """Make a PDF with one page for each step."""
    file = BytesIO()
    canvas = Canvas(file, pagesize=size)
    for step in steps:
        canvas.setFont("Helvetica", 20)
        step(canvas)
        canvas.showPage()
    canvas.save()
    return file.getvalue()


def texts(data: bytes) -> list[str]:
    return [word.text for word in read_words(data)]


def test_every_word_is_read_in_order() -> None:
    words = read_words(make_invoice_pdf(["Atelier Dupont", "Total TTC 246,90 €"], pages=2))

    page = ["Atelier", "Dupont", "Total", "TTC", "246,90", "€"]
    assert [word.text for word in words] == page * 2
    assert [word.page for word in words] == [1] * 6 + [2] * 6
    assert [word.id for word in words] == list(range(12))
    assert all(word.score == 1 for word in words)
    assert all(0 <= word.x0 < word.x1 <= 1 and 0 <= word.y0 < word.y1 <= 1 for word in words)


def test_two_columns_on_one_line_are_read_from_left_to_right() -> None:
    def page(canvas: Canvas) -> None:
        canvas.drawString(400, 500, "right")
        canvas.drawString(100, 500, "left")

    assert texts(draw(page)) == ["left", "right"]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Total 1\u00a0234,50 EUR", ["Total", "1 234,50", "EUR"]),
        ("Total 1 234,50 EUR", ["Total", "1 234,50", "EUR"]),
        ("-12 345 678,90", ["-12 345 678,90"]),
        ("2024 001", ["2024", "001"]),
        ("22 05 2024", ["22", "05", "2024"]),
        ("lot 12 1000", ["lot", "12", "1000"]),
    ],
)
def test_spaces_inside_a_number(line: str, expected: list[str]) -> None:
    assert texts(draw(lambda canvas: canvas.drawString(50, 500, line))) == expected


def test_spaces_are_wider_in_a_typewriter_font() -> None:
    def page(canvas: Canvas) -> None:
        canvas.setFont("Courier", 10)
        canvas.drawString(50, 500, "Total 45 620,96")

    assert texts(draw(page)) == ["Total", "45 620,96"]


def test_numbers_in_two_columns_stay_apart() -> None:
    def page(canvas: Canvas) -> None:
        canvas.drawString(100, 500, "2 ")  # the quantity
        canvas.drawString(150, 500, "100,00")  # the price

    assert texts(draw(page)) == ["2", "100,00"]


def turn(degrees: int) -> Callable[[Canvas], None]:
    def page(canvas: Canvas) -> None:
        canvas.drawString(200, 500, "TOTAL")
        canvas.setPageRotation(degrees)

    return page


def crop(canvas: Canvas) -> None:
    canvas.drawString(200, 500, "TOTAL")
    canvas.setCropBox((150, 90, 560, 700))


def crop_and_turn(canvas: Canvas) -> None:
    crop(canvas)
    canvas.setPageRotation(90)


@pytest.mark.parametrize(
    "page",
    [turn(0), turn(90), turn(180), turn(270), crop, crop_and_turn],
    ids=["straight", "90", "180", "270", "cropped", "cropped and turned"],
)
def test_the_position_matches_the_picture(page: Callable[[Canvas], None]) -> None:
    data = draw(page)
    [word] = read_words(data)
    picture = Image.open(BytesIO(render_page(data, 1))).convert("L")
    left, top, right, bottom = ImageOps.invert(picture).getbbox() or (0, 0, 0, 0)

    assert word.text == "TOTAL"
    assert (word.x0, word.x1) == pytest.approx(
        (left / picture.width, right / picture.width), abs=0.01
    )
    assert (word.y0, word.y1) == pytest.approx(
        (top / picture.height, bottom / picture.height), abs=0.01
    )


def test_words_outside_the_visible_page_are_ignored() -> None:
    def page(canvas: Canvas) -> None:
        canvas.drawString(200, 500, "seen")
        canvas.drawString(200, 20, "hidden")
        canvas.setCropBox((150, 90, 560, 700))

    assert texts(draw(page)) == ["seen"]


def test_text_typed_into_a_form_is_read_and_shown() -> None:
    def page(canvas: Canvas) -> None:
        canvas.acroForm.textfield(value="481,40", x=200, y=500, width=200, height=30)

    data = draw(page)
    picture = Image.open(BytesIO(render_page(data, 1))).convert("L")

    assert texts(data) == ["481,40"]
    left, top, right, bottom = ImageOps.invert(picture).getbbox() or (0, 0, 0, 0)
    assert left < right and top < bottom


def test_a_page_without_text_has_no_words() -> None:
    assert read_words(draw(lambda canvas: canvas.rect(100, 100, 50, 50))) == []


def test_the_picture_has_the_asked_size() -> None:
    data = draw(turn(0))

    assert Image.open(BytesIO(render_page(data, 1, dpi=72))).size == (WIDTH, HEIGHT)
    assert Image.open(BytesIO(render_page(data, 1, dpi=144))).size == (WIDTH * 2, HEIGHT * 2)


def test_a_giant_page_does_not_fill_the_memory() -> None:
    data = draw(turn(0), size=(14_000, 7_000))

    assert max(Image.open(BytesIO(render_page(data, 1))).size) <= MAX_SIDE
