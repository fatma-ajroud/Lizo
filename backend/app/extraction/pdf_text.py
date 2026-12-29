"""Step 2, read: the words written inside a PDF, and where they are on the page."""

import re
from collections.abc import Iterator
from ctypes import c_int
from dataclasses import dataclass, replace

from pypdfium2 import PdfPage, PdfTextPage, raw

from app.extraction.lines import to_lines
from app.extraction.pdfium import open_pdf
from app.extraction.types import Word

# PDFium gives positions in whole numbers, so ask for them on a very large page.
GRID = 1_000_000

HYPHEN_AT_LINE_END = "\x02"  # PDFium's own sign

# "1 234,50" is one number: up to three digits, then groups of exactly three.
NUMBER_START = re.compile(r"[-+(€$£]*\d{1,3}( \d{3})*")
NUMBER_REST = re.compile(r"\d{3}(?!\d)")
# The widest space inside a number, compared with the height of the text. A normal space is
# about 0.25, or 0.6 in a typewriter font. Two columns are much further apart.
MAX_NUMBER_GAP = 0.8


@dataclass(frozen=True)
class _Piece:
    """Some text and its place, in points from the top left of the page as it is shown."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float

    def join(self, other: "_Piece", separator: str = "") -> "_Piece":
        return _Piece(
            self.text + separator + other.text,
            min(self.x0, other.x0),
            min(self.y0, other.y0),
            max(self.x1, other.x1),
            max(self.y1, other.y1),
        )


def read_words(data: bytes) -> list[Word]:
    """Read every word, in reading order. A scanned page has none: it is only a picture."""
    words: list[Word] = []
    with open_pdf(data) as document:
        document.init_forms()
        for index in range(len(document)):
            if document.formenv:  # the file is a form
                page = document[index]
                page.flatten()  # makes what was typed into it part of the page
                page.close()

            page = document[index]
            text_page = page.get_textpage()
            try:
                words += _read_page(page, text_page, number=index + 1)
            finally:
                text_page.close()
                page.close()

    in_order = [word for line in to_lines(words) for word in line]
    return [replace(word, id=number) for number, word in enumerate(in_order)]


def _read_page(page: PdfPage, text_page: PdfTextPage, number: int) -> Iterator[Word]:
    width, height = page.get_size()
    for piece in _join_numbers(_split_words(page, text_page)):
        x0, x1 = (min(max(x / width, 0), 1) for x in (piece.x0, piece.x1))
        y0, y1 = (min(max(y / height, 0), 1) for y in (piece.y0, piece.y1))
        if x0 < x1 and y0 < y1:  # otherwise the word is outside the visible page
            yield Word(0, number, piece.text, x0, y0, x1, y1)


def _split_words(page: PdfPage, text_page: PdfTextPage) -> Iterator[_Piece]:
    word: _Piece | None = None
    for index in range(text_page.count_chars()):
        character = chr(raw.FPDFText_GetUnicode(text_page, index))
        if character == HYPHEN_AT_LINE_END:
            character = "-"
        if character.isspace() or not character.isprintable():
            if word:
                yield word
            word = None
        else:
            piece = _locate(page, text_page, index, character)
            word = word.join(piece) if word else piece
    if word:
        yield word


def _locate(page: PdfPage, text_page: PdfTextPage, index: int, character: str) -> _Piece:
    """PDF files count from the bottom left, before the page is turned or cropped."""
    width, height = page.get_size()
    left, bottom, right, top = text_page.get_charbox(index, loose=True)
    xs, ys = [], []
    for x, y in ((left, bottom), (right, top)):
        shown_x, shown_y = c_int(), c_int()
        raw.FPDF_PageToDevice(page, 0, 0, GRID, GRID, 0, x, y, shown_x, shown_y)
        xs.append(shown_x.value / GRID * width)
        ys.append(shown_y.value / GRID * height)
    return _Piece(character, min(xs), min(ys), max(xs), max(ys))


def _join_numbers(pieces: Iterator[_Piece]) -> Iterator[_Piece]:
    """PDFium turns every kind of space into the same one, so the distance has to decide."""
    previous: _Piece | None = None
    for piece in pieces:
        if previous and _is_same_number(previous, piece):
            previous = previous.join(piece, " ")
            continue
        if previous:
            yield previous
        previous = piece
    if previous:
        yield previous


def _is_same_number(a: _Piece, b: _Piece) -> bool:
    if not (NUMBER_START.fullmatch(a.text) and NUMBER_REST.match(b.text)):
        return False
    gap_x = max(b.x0 - a.x1, a.x0 - b.x1)
    gap_y = max(b.y0 - a.y1, a.y0 - b.y1)
    text_height = min(b.x1 - b.x0, b.y1 - b.y0)  # three digits are always wider than high
    return max(gap_x, gap_y) <= MAX_NUMBER_GAP * text_height
