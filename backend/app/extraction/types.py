from dataclasses import dataclass
from enum import StrEnum


class FieldName(StrEnum):
    SELLER = "seller"
    NUMBER = "number"
    ISSUE_DATE = "issue_date"
    CURRENCY = "currency"
    NET = "net"
    TAX = "tax"
    TOTAL = "total"


class Method(StrEnum):
    """Who suggested a value."""

    RULES = "rules"
    MODEL = "model"


class Confidence(StrEnum):
    VERIFIED = "verified"
    CHECK = "check"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Word:
    """A word on a page. Positions go from 0 to 1, starting at the top left."""

    id: int
    page: int  # from 1
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    score: float = 1.0  # how sure the reader is, from 0 to 1
