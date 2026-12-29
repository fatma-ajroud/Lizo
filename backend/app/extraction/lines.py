"""Put words back into the lines that a person sees."""

from collections.abc import Sequence

from app.extraction.types import Word


def to_lines(words: Sequence[Word]) -> list[list[Word]]:
    """Group words by line, from top to bottom, and from left to right in each line."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda word: (word.page, _middle(word))):
        # A big title can sit between two halves of a line, so look at a few lines above.
        for line in reversed(lines[-5:]):
            if _on_same_line(line[0], word):
                line.append(word)
                break
        else:
            lines.append([word])
    return [sorted(line, key=lambda word: word.x0) for line in lines]


def _on_same_line(a: Word, b: Word) -> bool:
    """The middle of each word must be inside the other: a big title is not on every line."""
    return a.page == b.page and a.y0 <= _middle(b) <= a.y1 and b.y0 <= _middle(a) <= b.y1


def _middle(word: Word) -> float:
    return (word.y0 + word.y1) / 2
