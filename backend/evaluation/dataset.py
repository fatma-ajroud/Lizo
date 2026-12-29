"""The invoices used to measure how accurate Lizo is, with their correct answers."""

import hashlib
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import pooch
from pydantic import BaseModel, ConfigDict, TypeAdapter

from app.extraction.text import normalize_text

Split = Literal["tune", "report"]

MANIFEST = Path(__file__).with_name("manifest.json")
# Invoices that have no link of their own, because their authors publish them in one big archive.
FILES = Path(__file__).with_name("files")
TUNE_PERCENT = 60


class Expected(BaseModel):
    """The correct answers. None means that the invoice does not show this value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    seller: str | None
    number: str | None
    issue_date: date | None
    currency: str | None
    net: Decimal | None
    tax: Decimal | None
    total: Decimal | None


class Case(BaseModel):
    """One test file. The clean, scanned and photographed versions share a group."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    group: str
    language: Literal["en", "fr"]
    condition: Literal["clean", "scan", "photo"]
    url: str | None = None  # without one, the file is in the "files" folder
    sha256: str
    expected: Expected

    @property
    def split(self) -> Split:
        """Choose the half from the seller's name, so a layout is never in both."""
        seller = normalize_text(self.expected.seller or self.group)
        fingerprint = hashlib.sha256(seller.encode()).hexdigest()
        return "tune" if int(fingerprint, 16) % 100 < TUNE_PERCENT else "report"


def load_cases(split: Split) -> list[Case]:
    cases = TypeAdapter(list[Case]).validate_json(MANIFEST.read_bytes())
    return [case for case in cases if case.split == split]


def fetch(case: Case, cache_dir: Path) -> Path:
    """Download the file once. Raises ValueError if it is not the file we expect."""
    if case.url is None:
        path = FILES / f"{case.id}.pdf"
        if hashlib.sha256(path.read_bytes()).hexdigest() != case.sha256:
            raise ValueError(f"the hash of {path.name} is not the expected one")
        return path

    name = case.id + Path(urlsplit(case.url).path).suffix
    files = pooch.create(
        path=cache_dir,
        base_url="",
        registry={name: f"sha256:{case.sha256}"},
        urls={name: case.url},
        retry_if_failed=8,  # the website sometimes asks us to slow down
    )
    return Path(files.fetch(name))
