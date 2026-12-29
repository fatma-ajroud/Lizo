"""Draw a page with text, so that a test shows what the invoice looks like."""

import re
from textwrap import dedent

from app.extraction.types import Word

LETTER_WIDTH = 0.0125
LINE_HEIGHT = 0.03


def page(text: str, number: int = 1, first_id: int = 0) -> list[Word]:
    """Every word is placed as in the text. A number such as "1 234,50" is one word."""
    words: list[Word] = []
    for row, line in enumerate(dedent(text).strip("\n").splitlines()):
        for match in re.finditer(r"\d{1,3}(?: \d{3})+(?!\d)\S*|\S+", line):
            words.append(
                Word(
                    id=first_id + len(words),
                    page=number,
                    text=match[0],
                    x0=match.start() * LETTER_WIDTH,
                    y0=row * LINE_HEIGHT,
                    x1=match.end() * LETTER_WIDTH,
                    y1=row * LINE_HEIGHT + 0.02,
                )
            )
    return words
