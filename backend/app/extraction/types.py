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
