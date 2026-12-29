"""Find the seller, which has no label: it is only the first company name on the page."""

from collections.abc import Iterable, Sequence

from app.extraction.label_search import Part, columns
from app.extraction.labels import CUSTOMER_LABELS, LEGAL_FORMS
from app.extraction.value_readers import Value

TOP_OF_THE_PAGE = 1 / 3
SAME_COLUMN = 0.02  # small differences in position, as a part of the page's width
DASHES = {"-", "–", "—"}


def find_seller(lines: Iterable[Sequence[Part]]) -> Value | None:
    """Only accept a name with a legal form, such as SARL or Ltd, at the top of page 1."""
    customer_columns: list[float] = []
    for column in (column for line in lines for column in columns(line)):
        first = column[0].word
        if first.page != 1 or first.y0 > TOP_OF_THE_PAGE:
            return None

        column = _without_address(column)
        names = [name for part in column for name in part.names]
        if _is_customer_label(names):
            customer_columns.append(first.x0)
        elif len(names) > 1 and names[-1] in LEGAL_FORMS:
            # A name under "Bill to" is the customer's.
            if any(first.x0 >= left - SAME_COLUMN for left in customer_columns):
                continue
            words = tuple(dict.fromkeys(part.word for part in column))
            return Value(" ".join(word.text for word in words), words)
    return None


def _without_address(column: list[Part]) -> list[Part]:
    """Cut "Dupont SAS - 12 rue des Lilas" at the dash, but keep "Dupont - Martin SAS" whole."""
    for index in range(1, len(column)):
        before = column[index - 1].names
        if column[index].word.text in DASHES and before and before[-1] in LEGAL_FORMS:
            return column[:index]
    return column


def _is_customer_label(names: Sequence[str]) -> bool:
    return any(names[: len(label)] == label for label in map(str.split, CUSTOMER_LABELS))
