"""Simplify text, so that the same name written differently can be compared."""

import re

from anyascii import anyascii


def normalize_text(text: str) -> str:
    """Simplify text to compare it: no accents, capitals or punctuation. Never show the result."""
    plain = anyascii(text.replace("°", "o")).lower()
    plain = re.sub(r"\b([a-z])\.", r"\1", plain)  # "s.a.r.l." becomes "sarl"
    return " ".join(re.findall(r"[a-z0-9]+", plain))
