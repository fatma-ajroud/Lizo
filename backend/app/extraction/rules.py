"""Step 4, propose: suggest values from the labels printed next to them."""

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.extraction.label_search import Label, Part, columns, find_labels, split_line
from app.extraction.lines import to_lines
from app.extraction.seller import find_seller
from app.extraction.suggestions import Suggestion
from app.extraction.types import FieldName, Method, Word
from app.extraction.value_readers import Value, read_amount, read_currency, read_date, read_number

LINES_BELOW = 2  # how far under a label its value can be


@dataclass(frozen=True)
class _Line:
    parts: list[Part]
    labels: list[Label]


@dataclass(frozen=True)
class _Found:
    """A value next to a label."""

    label: Label
    value: Value
    is_below: bool = False
    has_rate: bool = False  # a percentage is printed between the label and the value

    @property
    def doubt(self) -> tuple[bool, int]:
        """The smallest is the most reliable."""
        return self.is_below, self.label.rank


_Reader = Callable[[Sequence[Part]], Value | None]


def suggest_by_rules(words: Sequence[Word]) -> list[Suggestion]:
    """Give at most one suggestion for each field. No label means no suggestion."""
    lines = [_Line(parts, find_labels(parts)) for parts in map(split_line, to_lines(words))]

    total = _last(_find(lines, FieldName.TOTAL, read_amount))
    net = _last(_find(lines, FieldName.NET, read_amount))
    # The currency beside the total is the one to pay in.
    printed = [amount.currency for amount in (total, net) if amount and amount.currency]
    currency = printed[0] if printed else _first(_find(lines, FieldName.CURRENCY, read_currency))
    # American invoices write the month first.
    day_first = currency is None or currency.text != "USD"

    values = {
        FieldName.SELLER: find_seller(line.parts for line in lines),
        FieldName.NUMBER: _first(_find(lines, FieldName.NUMBER, read_number)),
        FieldName.ISSUE_DATE: _first(
            _find(lines, FieldName.ISSUE_DATE, lambda parts: read_date(parts, day_first))
        ),
        FieldName.CURRENCY: currency,
        FieldName.NET: net,
        FieldName.TAX: _add_taxes(_find(lines, FieldName.TAX, read_amount)),
        FieldName.TOTAL: total,
    }
    return [
        Suggestion(field, value.text, Method.RULES, tuple(word.id for word in value.words))
        for field, value in values.items()
        if value
    ]


def _find(lines: Sequence[_Line], field: FieldName, read: _Reader) -> Iterator[_Found]:
    """Look to the right of each label, and under it if there is nothing."""
    for index, line in enumerate(lines):
        for position, label in enumerate(line.labels):
            if label.field is not field:
                continue
            following = line.labels[position + 1 :]
            beside = line.parts[label.end : following[0].start if following else None]
            if value := read(beside):
                yield _Found(label, value, has_rate=any("%" in part.text for part in beside))
                continue
            below = _column_below(line, label, lines[index + 1 : index + 1 + LINES_BELOW])
            if value := read(below):
                yield _Found(label, value, is_below=True)


def _column_below(line: _Line, label: Label, next_lines: Sequence[_Line]) -> Sequence[Part]:
    first, last = line.parts[label.start].word, line.parts[label.end - 1].word
    for next_line in next_lines:
        for column in columns(next_line.parts):
            left, right = column[0].word, column[-1].word
            if left.page == first.page and left.x0 <= last.x1 and right.x1 >= first.x0:
                # Another label there means that this one has no value.
                return [] if find_labels(column) else column
    return []


def _first(found: Iterable[_Found]) -> Value | None:
    """The number and the date are at the top of the invoice."""
    best = min(found, key=lambda one: one.doubt, default=None)
    return best.value if best else None


def _last(found: Iterable[_Found]) -> Value | None:
    """Totals come after the list of products."""
    return _first(reversed(list(found)))


def _add_taxes(found: Iterable[_Found]) -> Value | None:
    """An invoice with two tax rates has two tax lines."""
    found = list(found)
    beside = [one for one in found if not one.is_below]
    if not beside:
        return _last(found)

    # Beside lines with a rate, a line without one is already their sum.
    without_rate = [one for one in beside if not one.has_rate]
    if 0 < len(without_rate) < len(beside):
        return without_rate[-1].value

    # The same line can be printed twice, for example in a summary of the taxes.
    values = {(one.label.name, one.value.text): one.value for one in beside}.values()
    total = sum((Decimal(value.text) for value in values), Decimal(0))
    return Value(str(total), tuple(word for value in values for word in value.words))
