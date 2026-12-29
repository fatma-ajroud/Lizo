"""Find the labels in a line of words."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.extraction.labels import CUSTOMER_LABELS, LABELS, OTHER_LABELS
from app.extraction.text import normalize_text
from app.extraction.types import FieldName, Word

# A wider space than this many letters separates two columns.
COLUMN_GAP = 3

# "Date:13/07/2026" and "n°F-12" are a label and a value without a space between them.
_LABEL_END = re.compile(r"(?<=[:°#])(?=[^\s:°#])")


@dataclass(frozen=True)
class Part:
    """A word, or a piece of one."""

    text: str
    word: Word
    names: tuple[str, ...]  # the simplified text, to compare with the labels
    starts_column: bool


@dataclass(frozen=True)
class Label:
    name: str
    field: FieldName | None  # None: a label that Lizo does not need
    rank: int  # 0 is the most reliable
    start: int  # where it is in the line
    end: int  # the first part after it


@dataclass(frozen=True)
class _Meaning:
    field: FieldName | None
    rank: int


def _meanings() -> dict[tuple[str, ...], _Meaning]:
    known = {tuple(name.split()): _Meaning(None, 0) for name in OTHER_LABELS + CUSTOMER_LABELS}
    for field, groups in LABELS.items():
        for rank, names in enumerate(groups):
            known |= {tuple(name.split()): _Meaning(field, rank) for name in names}
    return known


_KNOWN = _meanings()
_LONGEST = max(map(len, _KNOWN))


def split_line(line: Sequence[Word]) -> list[Part]:
    parts: list[Part] = []
    previous: Word | None = None
    for word in line:
        starts_column = previous is None or _is_far(previous, word)
        for text in _LABEL_END.split(word.text):
            names = tuple(normalize_text(text.replace("#", "no")).split())
            parts.append(Part(text, word, names, starts_column))
            starts_column = False
        previous = word
    return parts


def find_labels(parts: Sequence[Part]) -> list[Label]:
    """The longest label wins, so "Total HT" is never read as "Total"."""
    labels = []
    start = 0
    while start < len(parts):
        label = _label_at(parts, start)
        if label:
            labels.append(label)
        start = label.end if label else start + 1
    return labels


def columns(parts: Iterable[Part]) -> list[list[Part]]:
    """Cut a line where there is a wide space."""
    result: list[list[Part]] = []
    for part in parts:
        if part.starts_column:
            result.append([])
        result[-1].append(part)
    return result


def _label_at(parts: Sequence[Part], start: int) -> Label | None:
    names: list[str] = []
    best: Label | None = None
    for end in range(start, len(parts)):
        if len(names) >= _LONGEST or (end > start and parts[end].starts_column):
            break
        for name in parts[end].names:
            names.append(name)
            meaning = _KNOWN.get(tuple(names))
            # One word is not enough in the middle of a text: "Import VAT paid" is not the VAT.
            if meaning and (len(names) > 1 or parts[start].starts_column):
                best = Label(" ".join(names), meaning.field, meaning.rank, start, end + 1)
    return best


def _is_far(a: Word, b: Word) -> bool:
    letter = (a.x1 - a.x0 + b.x1 - b.x0) / (len(a.text) + len(b.text))
    return b.x0 - a.x1 > COLUMN_GAP * letter
